import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import core
from .applications import ApplicationStore
from .postgres_applications import PostgresApplicationStore
from .cosmos_applications import CosmosApplicationStore
from .telemetry import instrument_fastapi
from .agent import build_job_search_graph
from .browser import fetch_public_job_page_sync
from .cache import RedisJobCache
from .drafting import draft_application_material
from .resume import extract_resume_text, parse_resume_text
from .providers import GreenhouseProvider, LeverProvider, extract_required_experience, extract_skills
from .workflow import Status

app = FastAPI(
    title="Autonomous AI Job Search & Application Agent",
    version="2.0.0",
    description="Public ATS discovery, explainable candidate matching, and human-supervised application tracking.",
)


instrument_fastapi(app)


class AnalyzeRequest(BaseModel):
    records: list[dict[str, Any]]


class DiscoverRequest(BaseModel):
    provider: str = Field(pattern="^(greenhouse|lever)$")
    board: str = Field(min_length=1, max_length=100)
    company_name: str | None = Field(default=None, max_length=120)
    candidate_skills: list[str] = Field(default_factory=list)
    candidate_experience_years: float = Field(default=0, ge=0)
    candidate_location: str = ""
    candidate_employment_type: str = "Full-time"
    orchestration: str = Field(default="direct", pattern="^(direct|langgraph)$")


class BrowserInspectRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class ResumeTextRequest(BaseModel):
    resume_text: str = Field(min_length=1)


class DraftRequest(BaseModel):
    resume_text: str = Field(min_length=1)
    job: dict[str, Any]


class CreateApplicationRequest(BaseModel):
    job: dict[str, Any]
    notes: str = ""


class TransitionRequest(BaseModel):
    target: Status
    human_approved: bool = False


def _store() -> ApplicationStore:
    path = Path(os.environ.get("APPLICATION_DB_PATH", "data/applications.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    backend = os.environ.get("APPLICATION_STORE_BACKEND", "sqlite").casefold()
    if backend == "postgres":
        return PostgresApplicationStore()
    if backend == "cosmos":
        return CosmosApplicationStore()
    if backend != "sqlite":
        raise RuntimeError("APPLICATION_STORE_BACKEND must be sqlite, postgres, or cosmos")
    return ApplicationStore(path)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "autonomous_ai_job_search_agent"}


@app.post("/analyze")
def analyze(payload: AnalyzeRequest):
    errors = core.validate_records(payload.records)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    try:
        return {"result": core.analyze(payload.records)}
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/discover")
def discover(payload: DiscoverRequest) -> dict[str, Any]:
    try:
        provider = (
            GreenhouseProvider(payload.board, company_name=payload.company_name)
            if payload.provider == "greenhouse"
            else LeverProvider(payload.board, company_name=payload.company_name)
        )
        if os.environ.get("REDIS_URL"):
            cache = RedisJobCache()
            jobs = cache.get_or_fetch(f"ats:{payload.provider}:{payload.board}:{payload.company_name or ''}", provider.fetch_jobs)
        else:
            jobs = provider.fetch_jobs()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Public job-board request failed: {exc}") from exc

    if payload.orchestration == "langgraph":
        try:
            graph = build_job_search_graph()
            result = graph.invoke({
                "provider": payload.provider, "board": payload.board,
                "company_name": payload.company_name,
                "discovered_jobs": jobs,
                "candidate_skills": payload.candidate_skills,
                "candidate_experience_years": payload.candidate_experience_years,
                "candidate_location": payload.candidate_location,
                "candidate_employment_type": payload.candidate_employment_type,
            })
            jobs = result.get("discovered_jobs", jobs)
            return {"provider": payload.provider, "board": payload.board,
                    "jobs_found": len(jobs), "ranked_jobs": result.get("ranked_jobs", []),
                    "orchestration": "langgraph"}
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    records = []
    for job in jobs:
        records.append({
            **job,
            "skills": extract_skills(job.get("description", "")),
            "experience_years": extract_required_experience(job.get("description", "")),
            "candidate_skills": payload.candidate_skills,
            "candidate_experience_years": payload.candidate_experience_years,
            "candidate_location": payload.candidate_location,
            "candidate_employment_type": payload.candidate_employment_type,
        })
    return {"provider": payload.provider, "board": payload.board, "jobs_found": len(jobs),
            "ranked_jobs": core.analyze(records), "orchestration": "direct"}


@app.post("/applications")
def create_application(payload: CreateApplicationRequest):
    try:
        return _store().create(payload.job, payload.notes)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/applications")
def list_applications():
    return {"applications": _store().list()}


@app.get("/applications/{job_id}")
def get_application(job_id: str):
    application = _store().get(job_id)
    if application is None:
        raise HTTPException(status_code=404, detail="application not found")
    return application


@app.post("/applications/{job_id}/transition")
def transition_application(job_id: str, payload: TransitionRequest):
    try:
        return _store().transition(job_id, payload.target, human_approved=payload.human_approved)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/resume/parse")
def parse_resume(payload: ResumeTextRequest):
    try:
        return parse_resume_text(payload.resume_text)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/draft")
def draft(payload: DraftRequest):
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise HTTPException(status_code=503, detail="ANTHROPIC_API_KEY is required for application drafting")
    try:
        import anthropic
        client = anthropic.Anthropic()
        draft_text = draft_application_material(
            client,
            payload.resume_text,
            payload.job,
            model=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5"),
        )
        return {"draft": draft_text, "requires_human_review": True}
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Install optional dependencies with pip install -e '.[llm]'") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/browser/inspect")
def inspect_job_page(payload: BrowserInspectRequest) -> dict[str, str]:
    try:
        return fetch_public_job_page_sync(payload.url)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Public ATS page inspection failed: {exc}") from exc
