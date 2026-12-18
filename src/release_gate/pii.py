"""Pattern based personal data detection and redaction.

Only synthetic values appear in this repository. Detection here is a
release check, not a claim of complete personal data coverage.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PiiHit:
    kind: str
    start: int
    end: int


_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("card", re.compile(r"\b(?:\d[ -]?){15}\d\b")),
    ("phone", re.compile(r"\b(?:\+?1[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}\b")),
    ("account", re.compile(r"\baccount\s*(?:number|no\.?|#)?\s*[:=]?\s*\d{6,}\b", re.I)),
    ("sin_like", re.compile(r"\b\d{3} \d{3} \d{3}\b")),
)


def find_pii(text: str) -> list[PiiHit]:
    hits: list[PiiHit] = []
    occupied: list[tuple[int, int]] = []
    for kind, pattern in _PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < other_end and end > other_start for other_start, other_end in occupied):
                continue
            occupied.append((start, end))
            hits.append(PiiHit(kind=kind, start=start, end=end))
    return sorted(hits, key=lambda hit: hit.start)


def redact_pii(text: str) -> tuple[str, list[PiiHit]]:
    hits = find_pii(text)
    if not hits:
        return text, hits
    pieces: list[str] = []
    cursor = 0
    for hit in hits:
        pieces.append(text[cursor : hit.start])
        pieces.append(f"[REDACTED:{hit.kind}]")
        cursor = hit.end
    pieces.append(text[cursor:])
    return "".join(pieces), hits
