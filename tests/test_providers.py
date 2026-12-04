from autonomous_ai_job_search_agent.providers import GreenhouseProvider, LeverProvider


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        import json
        return json.dumps(self.payload).encode("utf-8")


def test_greenhouse_provider_normalizes_public_job_payload():
    def opener(request, timeout):
        assert "boards-api.greenhouse.io" in request.full_url
        return FakeResponse({
            "jobs": [{
                "id": 123,
                "title": "Data Engineer",
                "location": {"name": "Remote - US"},
                "content": "<p>Build <b>data pipelines</b>.</p>",
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
                "departments": [{"name": "Engineering"}],
                "offices": [],
            }]
        })

    jobs = GreenhouseProvider("acme", opener=opener).fetch_jobs()

    assert jobs[0]["job_id"] == "greenhouse:123"
    assert jobs[0]["title"] == "Data Engineer"
    assert jobs[0]["description"] == "Build data pipelines."


def test_lever_provider_normalizes_public_job_payload():
    def opener(request, timeout):
        assert "api.lever.co" in request.full_url
        return FakeResponse([{
            "id": "abc",
            "text": "ML Engineer",
            "categories": {"location": "New York", "commitment": "Full-time"},
            "descriptionPlain": "Build models.",
            "hostedUrl": "https://jobs.lever.co/acme/abc",
        }])

    jobs = LeverProvider("acme", opener=opener).fetch_jobs()

    assert jobs[0]["job_id"] == "lever:abc"
    assert jobs[0]["employment_type"] == "Full-time"
    assert jobs[0]["description"] == "Build models."


def test_board_identifiers_reject_url_injection():
    import pytest

    with pytest.raises(ValueError):
        GreenhouseProvider("https://evil.example")
    with pytest.raises(ValueError):
        LeverProvider("../company")


def test_company_label_overrides_board_token_in_normalized_greenhouse_job():
    def opener(request, timeout):
        return FakeResponse({"jobs": [{
            "id": 1, "title": "Engineer", "location": {"name": "Remote"},
            "content": "Python", "absolute_url": "https://example.org/job/1"
        }]})
    job = GreenhouseProvider("example-board", opener=opener, company_name="Example Inc").fetch_jobs()[0]
    assert job["company"] == "Example Inc"
