from autonomous_ai_job_search_agent.drafting import draft_application_material


class FakeClient:
    class Messages:
        @staticmethod
        def create(**kwargs):
            assert "CANDIDATE RESUME" in kwargs["messages"][0]["content"]
            assert "JOB DESCRIPTION" in kwargs["messages"][0]["content"]
            return type("Response", (), {"content": [type("Block", (), {"type": "text", "text": "Draft for review."})()]})()

    messages = Messages()


def test_application_draft_uses_resume_and_job_evidence():
    result = draft_application_material(
        FakeClient(),
        "Candidate has Python and SQL experience.",
        {"company": "Example Co", "title": "Data Engineer", "description": "Build data pipelines."},
    )
    assert result == "Draft for review."
