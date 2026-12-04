"""Read-only public job-board adapters for Greenhouse and Lever.

These adapters call documented public board JSON endpoints. They do not log in,
submit applications, bypass access controls, or scrape authenticated pages.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable
from urllib.request import Request, urlopen

_TOKEN = re.compile(r"^[A-Za-z0-9_-]{1,100}$")


def _fetch_json(url: str, opener: Callable[..., Any] = urlopen) -> Any:
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "job-search-agent/1.0"})
    with opener(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def _plain_text(value: str | None) -> str:
    if not value:
        return ""
    value = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", value)
    value = re.sub(r"(?s)<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    return re.sub(r"\s+([,.!?;:])", r"\1", value)


class GreenhouseProvider:
    """Fetch open roles from one public Greenhouse board token."""

    def __init__(self, board_token: str, opener: Callable[..., Any] = urlopen, company_name: str | None = None):
        if not _TOKEN.fullmatch(board_token):
            raise ValueError("invalid Greenhouse board token")
        self.board_token, self.opener = board_token, opener
        self.company_name = company_name or board_token

    def fetch_jobs(self) -> list[dict[str, Any]]:
        payload = _fetch_json(
            f"https://boards-api.greenhouse.io/v1/boards/{self.board_token}/jobs?content=true",
            self.opener,
        )
        jobs = []
        for item in payload.get("jobs", []):
            location = (item.get("location") or {}).get("name", "")
            departments = [entry.get("name", "") for entry in item.get("departments", [])]
            offices = [entry.get("name", "") for entry in item.get("offices", [])]
            jobs.append({
                "job_id": f"greenhouse:{item.get('id')}",
                "provider": "greenhouse",
                "company": self.company_name,
                "title": item.get("title", ""),
                "location": location,
                "employment_type": "unknown",
                "description": _plain_text(item.get("content")),
                "url": item.get("absolute_url", ""),
                "department": ", ".join(filter(None, departments)),
                "office": ", ".join(filter(None, offices)),
                "source_updated_at": item.get("updated_at"),
            })
        return jobs


class LeverProvider:
    """Fetch open roles from one public Lever site slug."""

    def __init__(self, site_slug: str, opener: Callable[..., Any] = urlopen, company_name: str | None = None):
        if not _TOKEN.fullmatch(site_slug):
            raise ValueError("invalid Lever site slug")
        self.site_slug, self.opener = site_slug, opener
        self.company_name = company_name or site_slug

    def fetch_jobs(self) -> list[dict[str, Any]]:
        payload = _fetch_json(
            f"https://api.lever.co/v0/postings/{self.site_slug}?mode=json",
            self.opener,
        )
        jobs = []
        for item in payload:
            categories = item.get("categories") or {}
            jobs.append({
                "job_id": f"lever:{item.get('id')}",
                "provider": "lever",
                "company": self.company_name,
                "title": item.get("text", ""),
                "location": categories.get("location", ""),
                "employment_type": categories.get("commitment", "unknown"),
                "department": categories.get("department", ""),
                "team": categories.get("team", ""),
                "description": _plain_text(item.get("descriptionPlain") or item.get("description")),
                "url": item.get("hostedUrl", ""),
                "source_updated_at": item.get("createdAt"),
            })
        return jobs


SKILL_TERMS = (
    "Python", "SQL", "Java", "JavaScript", "TypeScript", "C++", "Go", "Scala",
    "Spark", "PySpark", "Airflow", "dbt", "Snowflake", "BigQuery", "Databricks",
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Kafka",
    "FastAPI", "Django", "React", "Machine Learning", "Deep Learning",
    "NLP", "LLM", "RAG", "LangChain", "LangGraph", "PyTorch", "TensorFlow",
    "PostgreSQL", "MongoDB", "Redis", "ETL", "ELT",
)


def extract_skills(text: str) -> list[str]:
    """Extract only exact vocabulary matches; this is a transparent baseline, not an NLP parser."""
    lowered = text.casefold()
    found = []
    for skill in SKILL_TERMS:
        pattern = r"(?<![a-z0-9])" + re.escape(skill.casefold()) + r"(?![a-z0-9])"
        if re.search(pattern, lowered):
            found.append(skill)
    return sorted(found, key=str.casefold)


def extract_required_experience(text: str) -> float:
    """Extract an explicit minimum experience requirement; otherwise return zero."""
    patterns = (
        r"(\d+(?:\.\d+)?)\+?\s+years?\s+(?:of\s+)?(?:relevant\s+)?experience",
        r"minimum\s+of\s+(\d+(?:\.\d+)?)\s+years?",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return float(match.group(1))
    return 0.0
