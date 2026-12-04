import pytest

from autonomous_ai_job_search_agent.browser import fetch_public_job_page_sync


def test_browser_inspection_rejects_non_https_urls():
    with pytest.raises(ValueError):
        fetch_public_job_page_sync("http://boards.greenhouse.io/example/jobs/1")


def test_browser_inspection_rejects_unapproved_hosts():
    with pytest.raises(ValueError):
        fetch_public_job_page_sync("https://example.com/jobs/1")


@pytest.mark.parametrize(
    "url",
    [
        "https://user:pass@boards.greenhouse.io/example/jobs/1",
        "https://boards.greenhouse.io:8443/example/jobs/1",
        "https://boards.greenhouse.io:bad/example/jobs/1",
    ],
)
def test_browser_inspection_rejects_credentials_and_nonstandard_ports(url):
    with pytest.raises(ValueError):
        fetch_public_job_page_sync(url)
