import pytest

from autonomous_ai_job_search_agent.resume import parse_resume_text


def test_resume_parser_extracts_explicit_skills_and_experience():
    result = parse_resume_text(
        "Data Engineer with 4+ years of experience using Python, SQL, Spark, and Snowflake."
    )
    assert result["experience_years"] == 4.0
    assert result["skills"] == ["Python", "Snowflake", "Spark", "SQL"]
    assert result["extraction_method"] == "keyword_vocabulary_and_explicit_years_pattern"


def test_resume_parser_does_not_infer_missing_experience():
    result = parse_resume_text("Built Python and SQL data pipelines.")
    assert result["experience_years"] == 0.0


def test_resume_parser_rejects_empty_text():
    with pytest.raises(ValueError):
        parse_resume_text("  ")
