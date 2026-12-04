from fastapi.testclient import TestClient

from autonomous_ai_job_search_agent import api


client = TestClient(api.app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_discover_ranks_normalized_public_jobs(monkeypatch):
    def fake_provider(board, company_name=None):
        assert board == "example"
        assert company_name == "Example Incorporated"

        class Provider:
            def fetch_jobs(self):
                return [{
                    "job_id": "greenhouse:1",
                    "provider": "greenhouse",
                    "company": company_name,
                    "title": "Data Engineer",
                    "location": "unknown",
                    "employment_type": "unknown",
                    "description": "Python SQL Spark",
                    "url": "https://example.org/jobs/1",
                }]
        return Provider()

    monkeypatch.setattr(api, "GreenhouseProvider", fake_provider)
    response = client.post("/discover", json={
        "provider": "greenhouse",
        "board": "example",
        "company_name": "Example Incorporated",
        "candidate_skills": ["Python", "SQL"],
        "candidate_experience_years": 3,
        "candidate_location": "Remote",
        "candidate_employment_type": "Full-time",
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["jobs_found"] == 1
    assert payload["ranked_jobs"][0]["job_id"] == "greenhouse:1"
    assert payload["ranked_jobs"][0]["company"] == "Example Incorporated"
    assert payload["ranked_jobs"][0]["matched_skills"] == ["python", "sql"]


def test_resume_parse_endpoint_returns_transparent_profile():
    response = client.post("/resume/parse", json={
        "resume_text": "Data Engineer with 4 years experience using Python and SQL."
    })
    assert response.status_code == 200
    assert response.json()["experience_years"] == 4.0
    assert set(response.json()["skills"]) == {"Python", "SQL"}


def test_discover_rejects_invalid_provider():
    response = client.post("/discover", json={"provider": "unknown", "board": "example"})
    assert response.status_code == 422


def test_draft_requires_configured_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    response = client.post("/draft", json={
        "resume_text": "Python engineer",
        "job": {"company": "Example", "title": "Engineer"},
    })
    assert response.status_code == 503
