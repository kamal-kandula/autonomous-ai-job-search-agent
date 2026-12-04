import pytest

from autonomous_ai_job_search_agent.applications import ApplicationStore
from autonomous_ai_job_search_agent.workflow import Status


def sample_job():
    return {
        "job_id": "greenhouse:101",
        "company": "Example Co",
        "title": "Data Engineer",
        "url": "https://boards.greenhouse.io/example/jobs/101",
    }


def test_application_store_persists_records_and_status(tmp_path):
    path = tmp_path / "applications.sqlite3"
    store = ApplicationStore(path)
    created = store.create(sample_job(), notes="Review role requirements")
    assert created["status"] == Status.DISCOVERED.value

    store.transition("greenhouse:101", Status.ANALYZED)
    store.transition("greenhouse:101", Status.DRAFTED)
    with pytest.raises(PermissionError):
        store.transition("greenhouse:101", Status.APPROVED)

    approved = store.transition("greenhouse:101", Status.APPROVED, human_approved=True)
    assert approved["status"] == Status.APPROVED.value

    reopened = ApplicationStore(path)
    assert reopened.get("greenhouse:101")["status"] == Status.APPROVED.value
    assert len(reopened.list()) == 1


def test_application_store_rejects_duplicate_and_invalid_records(tmp_path):
    store = ApplicationStore(tmp_path / "applications.sqlite3")
    with pytest.raises(ValueError, match="missing required fields"):
        store.create({"job_id": "incomplete"})
    store.create(sample_job())
    with pytest.raises(ValueError, match="already exists"):
        store.create(sample_job())


def test_submission_requires_human_approval(tmp_path):
    store = ApplicationStore(tmp_path / "applications.sqlite3")
    store.create(sample_job())
    store.transition("greenhouse:101", Status.ANALYZED)
    store.transition("greenhouse:101", Status.DRAFTED)
    store.transition("greenhouse:101", Status.APPROVED, human_approved=True)
    with pytest.raises(PermissionError):
        store.transition("greenhouse:101", Status.SUBMITTED)
    result = store.transition("greenhouse:101", Status.SUBMITTED, human_approved=True)
    assert result["status"] == Status.SUBMITTED.value
