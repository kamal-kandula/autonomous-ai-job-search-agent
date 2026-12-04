"""Optional Azure Cosmos DB application tracker backend."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from .workflow import Status, transition


class CosmosApplicationStore:
    def __init__(self):
        try:
            from azure.cosmos import CosmosClient, PartitionKey
        except ImportError as exc:
            raise RuntimeError("Cosmos DB storage requires pip install -e '.[cosmos]'") from exc
        endpoint = os.environ.get("COSMOS_ENDPOINT")
        key = os.environ.get("COSMOS_KEY")
        if not endpoint or not key:
            raise RuntimeError("Set COSMOS_ENDPOINT and COSMOS_KEY")
        client = CosmosClient(endpoint, credential=key)
        database = client.create_database_if_not_exists(os.environ.get("COSMOS_DATABASE", "job-search"))
        self.container = database.create_container_if_not_exists(
            id=os.environ.get("COSMOS_CONTAINER", "applications"),
            partition_key=PartitionKey(path="/company"),
        )

    def create(self, job: dict[str, Any], notes: str = ""):
        required = ("job_id", "company", "title", "url")
        missing = [field for field in required if not str(job.get(field, "")).strip()]
        if missing:
            raise ValueError(f"job is missing required fields: {', '.join(missing)}")
        now = datetime.now(timezone.utc).isoformat()
        item = {
            "id": job["job_id"], "job_id": job["job_id"], "company": job["company"],
            "title": job["title"], "job_url": job["url"], "status": Status.DISCOVERED.value,
            "notes": notes, "created_at": now, "updated_at": now,
        }
        try:
            return self.container.create_item(item)
        except Exception as exc:
            if "Conflict" in type(exc).__name__ or getattr(exc, "status_code", None) == 409:
                raise ValueError(f"application already exists for {job['job_id']}") from exc
            raise

    def get(self, job_id: str):
        query = "SELECT * FROM c WHERE c.id = @id"
        rows = list(self.container.query_items(
            query=query, parameters=[{"name": "@id", "value": job_id}],
            enable_cross_partition_query=True,
        ))
        return rows[0] if rows else None

    def list(self):
        return list(self.container.query_items(
            query="SELECT * FROM c ORDER BY c.updated_at DESC",
            enable_cross_partition_query=True,
        ))

    def transition(self, job_id: str, target: Status, human_approved: bool = False):
        current = self.get(job_id)
        if current is None:
            raise KeyError(f"application not found: {job_id}")
        next_status = transition(Status(current["status"]), target, human_approved=human_approved)
        current["status"] = next_status.value
        current["updated_at"] = datetime.now(timezone.utc).isoformat()
        return self.container.replace_item(item=job_id, body=current)
