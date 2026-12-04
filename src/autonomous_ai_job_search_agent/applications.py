from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .workflow import Status, transition


class ApplicationStore:
    """SQLite-backed application tracker with explicit workflow transitions."""

    def __init__(self, path: str | Path):
        self.path = str(path)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS applications (
                    job_id TEXT PRIMARY KEY,
                    company TEXT NOT NULL,
                    title TEXT NOT NULL,
                    job_url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def create(self, job: dict[str, Any], notes: str = "") -> dict[str, Any]:
        required = ("job_id", "company", "title", "url")
        missing = [field for field in required if not str(job.get(field, "")).strip()]
        if missing:
            raise ValueError(f"job is missing required fields: {', '.join(missing)}")
        now = datetime.now(timezone.utc).isoformat()
        try:
            with self._connect() as connection:
                connection.execute(
                    """INSERT INTO applications
                    (job_id, company, title, job_url, status, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (job["job_id"], job["company"], job["title"], job["url"],
                     Status.DISCOVERED.value, notes, now, now),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"application already exists for {job['job_id']}") from exc
        return self.get(job["job_id"])

    def transition(self, job_id: str, target: Status, human_approved: bool = False) -> dict[str, Any]:
        current = self.get(job_id)
        if current is None:
            raise KeyError(f"application not found: {job_id}")
        next_status = transition(Status(current["status"]), target, human_approved=human_approved)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            connection.execute(
                "UPDATE applications SET status=?, updated_at=? WHERE job_id=?",
                (next_status.value, now, job_id),
            )
        return self.get(job_id)

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM applications WHERE job_id=?", (job_id,)
            ).fetchone()
        return dict(row) if row else None

    def list(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM applications ORDER BY updated_at DESC, job_id"
            ).fetchall()
        return [dict(row) for row in rows]
