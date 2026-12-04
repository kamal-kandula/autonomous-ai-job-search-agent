"""Optional PostgreSQL application tracker backend."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from .workflow import Status, transition


class PostgresApplicationStore:
    def __init__(self, dsn: str | None = None):
        self.dsn = dsn or os.environ.get("DATABASE_URL")
        if not self.dsn:
            raise RuntimeError("Set DATABASE_URL to enable PostgreSQL application storage")
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError("PostgreSQL storage requires pip install -e '.[postgres]'") from exc
        self.psycopg = psycopg
        self.dict_row = dict_row
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    job_id TEXT PRIMARY KEY,
                    company TEXT NOT NULL,
                    title TEXT NOT NULL,
                    job_url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL
                )
            """)

    def _connect(self):
        return self.psycopg.connect(self.dsn, row_factory=self.dict_row)

    def create(self, job: dict[str, Any], notes: str = "") -> dict[str, Any]:
        required = ("job_id", "company", "title", "url")
        missing = [field for field in required if not str(job.get(field, "")).strip()]
        if missing:
            raise ValueError(f"job is missing required fields: {', '.join(missing)}")
        now = datetime.now(timezone.utc)
        try:
            with self._connect() as connection:
                connection.execute("""
                    INSERT INTO applications
                    (job_id, company, title, job_url, status, notes, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (job["job_id"], job["company"], job["title"], job["url"],
                      Status.DISCOVERED.value, notes, now, now))
        except Exception as exc:
            if "unique" in str(exc).casefold() or "duplicate" in str(exc).casefold():
                raise ValueError(f"application already exists for {job['job_id']}") from exc
            raise
        return self.get(job["job_id"])

    def get(self, job_id: str):
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM applications WHERE job_id=%s", (job_id,)).fetchone()
        return dict(row) if row else None

    def list(self):
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM applications ORDER BY updated_at DESC, job_id").fetchall()
        return [dict(row) for row in rows]

    def transition(self, job_id: str, target: Status, human_approved: bool = False):
        current = self.get(job_id)
        if current is None:
            raise KeyError(f"application not found: {job_id}")
        next_status = transition(Status(current["status"]), target, human_approved=human_approved)
        with self._connect() as connection:
            connection.execute(
                "UPDATE applications SET status=%s, updated_at=%s WHERE job_id=%s",
                (next_status.value, datetime.now(timezone.utc), job_id),
            )
        return self.get(job_id)
