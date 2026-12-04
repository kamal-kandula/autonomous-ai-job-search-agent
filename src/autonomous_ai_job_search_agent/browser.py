"""Optional Playwright reader for public job detail pages on approved ATS hosts."""
from __future__ import annotations

import asyncio
from urllib.parse import urlparse


ALLOWED_HOSTS = {
    "boards.greenhouse.io", "job-boards.greenhouse.io",
    "jobs.lever.co", "jobs.eu.lever.co",
}


async def fetch_public_job_page(url: str) -> dict[str, str]:
    parsed = urlparse(url)
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Invalid URL port") from exc
    hostname = (parsed.hostname or "").casefold()
    if (
        parsed.scheme.casefold() != "https"
        or hostname not in ALLOWED_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
    ):
        raise ValueError("Only credential-free HTTPS URLs on approved Greenhouse or Lever hosts (port 443) are allowed")
    try:
        from playwright.async_api import async_playwright
    except ImportError as exc:
        raise RuntimeError("Browser support requires pip install -e '.[browser]'") from exc
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        page = await browser.new_page()
        async def guard(route):
            request_url = urlparse(route.request.url)
            if request_url.scheme == "https" and request_url.hostname in ALLOWED_HOSTS:
                await route.continue_()
            else:
                await route.abort()
        await page.route("**/*", guard)
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            title = await page.title()
            text = await page.locator("body").inner_text()
            return {"url": url, "title": title, "text": text[:50000]}
        finally:
            await browser.close()


def fetch_public_job_page_sync(url: str) -> dict[str, str]:
    return asyncio.run(fetch_public_job_page(url))
