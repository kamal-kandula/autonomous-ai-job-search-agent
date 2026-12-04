"""LangGraph orchestration for a human-supervised job-search run."""
from __future__ import annotations

from typing import Any, TypedDict

from . import core
from .providers import GreenhouseProvider, LeverProvider, extract_required_experience, extract_skills


class JobSearchState(TypedDict, total=False):
    provider: str
    board: str
    company_name: str | None
    candidate_skills: list[str]
    candidate_experience_years: float
    candidate_location: str
    candidate_employment_type: str
    discovered_jobs: list[dict[str, Any]]
    ranked_jobs: list[dict[str, Any]]


def build_job_search_graph():
    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:
        raise RuntimeError("LangGraph workflow requires pip install -e '.[agentic]'") from exc

    def discover(state: JobSearchState) -> JobSearchState:
        if state.get("discovered_jobs") is not None:
            return {"discovered_jobs": state["discovered_jobs"]}
        provider_cls = GreenhouseProvider if state["provider"] == "greenhouse" else LeverProvider
        provider = provider_cls(state["board"], company_name=state.get("company_name"))
        return {"discovered_jobs": provider.fetch_jobs()}

    def rank(state: JobSearchState) -> JobSearchState:
        records = []
        for job in state.get("discovered_jobs", []):
            description = job.get("description", "")
            records.append({
                **job,
                "skills": extract_skills(description),
                "experience_years": extract_required_experience(description),
                "candidate_skills": state.get("candidate_skills", []),
                "candidate_experience_years": state.get("candidate_experience_years", 0),
                "candidate_location": state.get("candidate_location", ""),
                "candidate_employment_type": state.get("candidate_employment_type", "Full-time"),
            })
        return {"ranked_jobs": core.analyze(records)}

    workflow = StateGraph(JobSearchState)
    workflow.add_node("discover_public_jobs", discover)
    workflow.add_node("rank_against_profile", rank)
    workflow.set_entry_point("discover_public_jobs")
    workflow.add_edge("discover_public_jobs", "rank_against_profile")
    workflow.add_edge("rank_against_profile", END)
    return workflow.compile()
