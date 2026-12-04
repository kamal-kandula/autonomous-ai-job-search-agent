"""FastMCP tools exposing safe job discovery, matching, and application tracking."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastmcp import FastMCP

from . import core
from .applications import ApplicationStore
from .postgres_applications import PostgresApplicationStore
from .cosmos_applications import CosmosApplicationStore
from .providers import GreenhouseProvider, LeverProvider, extract_required_experience, extract_skills

mcp = FastMCP("Autonomous AI Job Search Agent")


def _store() -> ApplicationStore:
    path = Path(os.environ.get("APPLICATION_DB_PATH", "data/applications.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    backend = os.environ.get("APPLICATION_STORE_BACKEND", "sqlite").casefold()
    if backend == "postgres":
        return PostgresApplicationStore()
    if backend == "cosmos":
        return CosmosApplicationStore()
    return ApplicationStore(path)


@mcp.tool
def discover_public_jobs(
    provider: str,
    board: str,
    company_name: str = "",
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Read public Greenhouse or Lever postings. Does not log in or submit applications."""
    if provider not in {"greenhouse", "lever"}:
        raise ValueError("provider must be greenhouse or lever")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    cls = GreenhouseProvider if provider == "greenhouse" else LeverProvider
    return cls(board, company_name=company_name or None).fetch_jobs()[:limit]


@mcp.tool
def rank_jobs(
    jobs: list[dict[str, Any]],
    candidate_skills: list[str],
    candidate_experience_years: float = 0,
    candidate_location: str = "",
    candidate_employment_type: str = "Full-time",
) -> list[dict[str, Any]]:
    """Rank supplied job records with transparent skill, experience, location and type signals."""
    records = []
    for job in jobs:
        description = job.get("description", "")
        records.append({
            **job,
            "skills": extract_skills(description),
            "experience_years": extract_required_experience(description),
            "candidate_skills": candidate_skills,
            "candidate_experience_years": candidate_experience_years,
            "candidate_location": candidate_location,
            "candidate_employment_type": candidate_employment_type,
        })
    return core.analyze(records)


@mcp.tool
def track_application(job: dict[str, Any], notes: str = "") -> dict[str, Any]:
    """Create a discovered application record. Later transitions still require human approval."""
    return _store().create(job, notes)


@mcp.tool
def get_application_status(job_id: str) -> dict[str, Any]:
    """Retrieve the current human-supervised application tracker state."""
    result = _store().get(job_id)
    if result is None:
        raise ValueError("application not found")
    return result


if __name__ == "__main__":
    mcp.run()
