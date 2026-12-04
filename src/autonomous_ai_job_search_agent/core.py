from __future__ import annotations

from collections.abc import Iterable, Mapping
from math import isfinite
from typing import Any

DEFAULT_WEIGHTS = {
    "skills": 0.55,
    "experience": 0.25,
    "location": 0.10,
    "employment_type": 0.10,
}


def _normalise_terms(values: Any, field: str) -> set[str]:
    if values is None:
        return set()
    if isinstance(values, str) or not isinstance(values, Iterable):
        raise ValueError(f"{field} must be a list of strings")
    terms = set()
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must contain non-empty strings")
        terms.add(value.strip().casefold())
    return terms


def _number(value: Any, field: str, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be numeric") from exc
    if not isfinite(result) or result < 0:
        raise ValueError(f"{field} must be a finite, non-negative number")
    return result


def validate_records(records: Any) -> list[str]:
    """Return input errors without raising, suitable for API request validation."""
    if not isinstance(records, list):
        return ["records must be a list"]
    errors: list[str] = []
    seen: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            errors.append(f"record[{index}] must be an object")
            continue
        job_id = record.get("job_id")
        if not isinstance(job_id, str) or not job_id.strip():
            errors.append(f"record[{index}].job_id must be a non-empty string")
        elif job_id in seen:
            errors.append(f"record[{index}].job_id is duplicated")
        else:
            seen.add(job_id)
        for field in ("skills", "candidate_skills"):
            try:
                _normalise_terms(record.get(field, []), field)
            except ValueError as exc:
                errors.append(f"record[{index}].{exc}")
        for field in ("experience_years", "candidate_experience_years"):
            try:
                _number(record.get(field), field)
            except ValueError as exc:
                errors.append(f"record[{index}].{exc}")
    return errors


def _score_experience(candidate_years: float, required_years: float) -> float:
    if required_years == 0:
        return 1.0
    return min(candidate_years / required_years, 1.0)


def _score_category(candidate_value: str | None, required_value: str | None) -> float:
    if not required_value or required_value.casefold() in {"any", "flexible", "unknown", "not specified"}:
        return 1.0
    if not candidate_value:
        return 0.0
    return float(candidate_value.strip().casefold() == required_value.strip().casefold())


def analyze(records: list[dict[str, Any]], weights: Mapping[str, float] | None = None) -> list[dict[str, Any]]:
    """Rank job records using transparent skill, experience, location and type signals.

    Each record contains job requirements and the candidate attributes used for comparison.
    Weights are normalised, so callers can change their relative importance without having
    to make them sum to one.
    """
    errors = validate_records(records)
    if errors:
        raise ValueError("; ".join(errors))

    chosen = dict(DEFAULT_WEIGHTS if weights is None else weights)
    if set(chosen) != set(DEFAULT_WEIGHTS):
        raise ValueError(f"weights must contain exactly: {', '.join(DEFAULT_WEIGHTS)}")
    chosen = {key: _number(value, f"weights.{key}") for key, value in chosen.items()}
    total_weight = sum(chosen.values())
    if total_weight <= 0:
        raise ValueError("at least one weight must be greater than zero")
    chosen = {key: value / total_weight for key, value in chosen.items()}

    ranked = []
    for record in records:
        required = _normalise_terms(record.get("skills", []), "skills")
        candidate = _normalise_terms(record.get("candidate_skills", []), "candidate_skills")
        matched = sorted(required & candidate)
        missing = sorted(required - candidate)
        skill_score = len(matched) / len(required) if required else 1.0
        experience_score = _score_experience(
            _number(record.get("candidate_experience_years"), "candidate_experience_years"),
            _number(record.get("experience_years"), "experience_years"),
        )
        location_score = _score_category(record.get("candidate_location"), record.get("location"))
        type_score = _score_category(record.get("candidate_employment_type"), record.get("employment_type"))
        components = {
            "skills": skill_score,
            "experience": experience_score,
            "location": location_score,
            "employment_type": type_score,
        }
        score = sum(components[key] * chosen[key] for key in chosen)
        ranked.append({
            "job_id": record["job_id"],
            "company": record.get("company"),
            "title": record.get("title"),
            "score": round(score, 4),
            "score_breakdown": {key: round(value, 4) for key, value in components.items()},
            "matched_skills": matched,
            "missing_skills": missing,
        })
    return sorted(ranked, key=lambda item: (-item["score"], item["job_id"]))
