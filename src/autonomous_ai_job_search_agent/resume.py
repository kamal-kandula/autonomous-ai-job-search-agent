from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .providers import extract_skills

YEARS_PATTERNS = (
    re.compile(r"(\d+(?:\.\d+)?)\+?\s+years?\s+(?:of\s+)?experience", re.I),
    re.compile(r"experience\s*[:\-]\s*(\d+(?:\.\d+)?)\s+years?", re.I),
)


def parse_resume_text(text: str) -> dict[str, Any]:
    """Extract a transparent candidate profile from resume text.

    Skill extraction is vocabulary-based and experience is inferred only from
    explicit 'N years experience' statements; it is not a full CV parser.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("resume text must be a non-empty string")
    years = 0.0
    for pattern in YEARS_PATTERNS:
        match = pattern.search(text)
        if match:
            years = float(match.group(1))
            break
    return {
        "skills": extract_skills(text),
        "experience_years": years,
        "source_characters": len(text),
        "extraction_method": "keyword_vocabulary_and_explicit_years_pattern",
    }


def extract_resume_text(path: str | Path) -> str:
    """Read TXT, PDF, or DOCX resumes; PDF/DOCX readers are optional extras."""
    file_path = Path(path)
    suffix = file_path.suffix.casefold()
    if suffix in {".txt", ".md"}:
        return file_path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("PDF resume parsing requires: pip install -e '.[documents]'") from exc
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(file_path)).pages)
    if suffix == ".docx":
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError("DOCX resume parsing requires: pip install -e '.[documents]'") from exc
        document = Document(str(file_path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    raise ValueError("supported resume formats are .txt, .md, .pdf, and .docx")
