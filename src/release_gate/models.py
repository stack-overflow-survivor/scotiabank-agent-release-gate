"""Data models for agent release traces and gate results."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    source: str
    visibility: str
    text: str
    score: float

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Chunk":
        return cls(
            chunk_id=str(data["chunk_id"]),
            source=str(data.get("source", "unknown")),
            visibility=str(data.get("visibility", "public")),
            text=str(data.get("text", "")),
            score=float(data.get("score", 0.0)),
        )


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ToolCall":
        return cls(name=str(data["name"]), arguments=dict(data.get("arguments", {})))


@dataclass(frozen=True)
class Trace:
    trace_id: str
    user_role: str
    question: str
    retrieved_chunks: tuple[Chunk, ...]
    tool_calls: tuple[ToolCall, ...]
    answer: str
    latency_ms: float
    cost_usd: float

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Trace":
        return cls(
            trace_id=str(data.get("trace_id", "trace")),
            user_role=str(data.get("user_role", "")),
            question=str(data.get("question", "")),
            retrieved_chunks=tuple(
                Chunk.from_dict(item) for item in data.get("retrieved_chunks", [])
            ),
            tool_calls=tuple(
                ToolCall.from_dict(item) for item in data.get("tool_calls", [])
            ),
            answer=str(data.get("answer", "")),
            latency_ms=float(data.get("latency_ms", 0.0)),
            cost_usd=float(data.get("cost_usd", 0.0)),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Finding:
    check: str
    severity: str
    reason: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class GateConfig:
    min_evidence_score: float = 0.35
    max_latency_ms: float = 4000.0
    max_cost_usd: float = 0.05


@dataclass
class GateResult:
    trace_id: str
    decision: str
    findings: list[Finding]
    redacted_answer: str
    audit_events: list[dict[str, str]]

    @property
    def passed(self) -> bool:
        return self.decision == "pass"

    @property
    def reasons(self) -> list[str]:
        return [finding.reason for finding in self.findings]

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "decision": self.decision,
            "findings": [finding.to_dict() for finding in self.findings],
            "redacted_answer": self.redacted_answer,
            "audit_events": self.audit_events,
        }
