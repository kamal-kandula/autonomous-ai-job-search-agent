from __future__ import annotations

from typing import Any


SYSTEM_PROMPT = """You are an application-writing assistant. Draft a concise, tailored application
message using only facts explicitly present in the candidate resume and job description.
Never invent employers, dates, degrees, achievements, metrics, tools, certifications, or work
authorization. Do not claim a skill unless the resume states it. If the evidence is weak,
omit the claim. Return only the draft and label it as a draft requiring candidate review."""


def draft_application_material(
    client: Any,
    resume_text: str,
    job: dict[str, Any],
    model: str = "claude-sonnet-4-5",
) -> str:
    if not resume_text.strip():
        raise ValueError("resume_text must be non-empty")
    if not job.get("title") or not job.get("company"):
        raise ValueError("job must include title and company")
    prompt = (
        "CANDIDATE RESUME (source of candidate facts):\n"
        + resume_text
        + "\n\nJOB DESCRIPTION (source of role requirements):\n"
        + str(job.get("description") or "")
        + "\n\nROLE METADATA:\n"
        + f"Company: {job['company']}\nTitle: {job['title']}\n"
        + f"Location: {job.get('location', 'Not specified')}\n"
        + "\nWrite a tailored application email of 150-220 words. "
        "Connect only supported candidate evidence to the role's requirements. "
        "Do not fabricate names, contact details, or application links."
    )
    response = client.messages.create(
        model=model,
        max_tokens=500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(block.text for block in response.content if block.type == "text").strip()
