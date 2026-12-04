import pytest

from autonomous_ai_job_search_agent import core


def job(**overrides):
    record = {
        "job_id": "job-1", "company": "Northwind", "title": "Data Engineer",
        "skills": ["Python", "SQL", "Spark"], "candidate_skills": ["python", "SQL"],
        "experience_years": 4, "candidate_experience_years": 3,
        "location": "Remote", "candidate_location": "remote",
        "employment_type": "Full-time", "candidate_employment_type": "Full-time",
    }
    record.update(overrides)
    return record


def test_ranks_stronger_match_first_and_is_deterministic():
    strong = job(job_id="a", candidate_skills=["Python", "SQL", "Spark"], candidate_experience_years=5)
    weak = job(job_id="b", candidate_skills=["Python"], candidate_experience_years=1, candidate_location="Miami")
    first = core.analyze([weak, strong])
    assert [item["job_id"] for item in first] == ["a", "b"]
    assert first == core.analyze([weak, strong])


def test_skill_matching_is_case_insensitive_and_reports_gaps():
    result = core.analyze([job()])[0]
    assert result["matched_skills"] == ["python", "sql"]
    assert result["missing_skills"] == ["spark"]


def test_experience_score_is_capped_at_one():
    result = core.analyze([job(candidate_experience_years=12)])[0]
    assert result["score_breakdown"]["experience"] == 1.0


def test_empty_requirements_do_not_divide_by_zero():
    result = core.analyze([job(skills=[], experience_years=0)])[0]
    assert result["score_breakdown"]["skills"] == 1.0
    assert result["score_breakdown"]["experience"] == 1.0


def test_weight_overrides_are_normalised():
    result = core.analyze([job()], {"skills": 10, "experience": 0, "location": 0, "employment_type": 0})[0]
    assert result["score"] == pytest.approx(2 / 3, abs=0.001)


@pytest.mark.parametrize("weights", [
    {"skills": 1},
    {"skills": -1, "experience": 1, "location": 1, "employment_type": 1},
    {"skills": 0, "experience": 0, "location": 0, "employment_type": 0},
])
def test_rejects_invalid_weights(weights):
    with pytest.raises(ValueError):
        core.analyze([job()], weights)


def test_rejects_duplicate_job_ids():
    with pytest.raises(ValueError, match="duplicated"):
        core.analyze([job(), job()])


def test_validation_reports_invalid_skills_and_experience():
    errors = core.validate_records([job(skills="Python", experience_years=-1)])
    assert any("skills must be a list" in error for error in errors)
    assert any("finite, non-negative" in error for error in errors)


def test_empty_input_returns_empty_ranking():
    assert core.analyze([]) == []


def test_unknown_job_board_fields_are_neutral_not_penalties():
    result = core.analyze([job(location="unknown", employment_type="unknown")])[0]
    assert result["score_breakdown"]["location"] == 1.0
    assert result["score_breakdown"]["employment_type"] == 1.0
