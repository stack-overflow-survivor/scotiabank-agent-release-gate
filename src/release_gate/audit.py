"""Hash chained audit events for gate decisions."""

from __future__ import annotations

import hashlib
import json
from typing import Any

GENESIS = "0" * 64


def _digest(previous: str, payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{previous}:{canonical}".encode("utf-8")).hexdigest()


class AuditChain:
    def __init__(self, trace_id: str) -> None:
        self.trace_id = trace_id
        self.events: list[dict[str, str]] = []
        self._previous = GENESIS

    def append(self, event: str, detail: str) -> dict[str, str]:
        payload = {"trace_id": self.trace_id, "event": event, "detail": detail}
        digest = _digest(self._previous, payload)
        record = {
            "trace_id": self.trace_id,
            "event": event,
            "detail": detail,
            "previous_hash": self._previous,
            "hash": digest,
        }
        self.events.append(record)
        self._previous = digest
        return record


def verify_chain(events: list[dict[str, str]]) -> bool:
    previous = GENESIS
    for record in events:
        if record.get("previous_hash") != previous:
            return False
        payload = {
            "trace_id": record.get("trace_id", ""),
            "event": record.get("event", ""),
            "detail": record.get("detail", ""),
        }
        if _digest(previous, payload) != record.get("hash"):
            return False
        previous = record["hash"]
    return True
