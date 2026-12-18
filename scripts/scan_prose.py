"""Scan public prose for dash and banned word violations.

Code blocks, inline code, URLs, and table separator rows are excluded,
matching the writing rules for this repository. Usage:
python3 scripts/scan_prose.py README.md path/to/draft.md
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

BANNED = [
    "delve", "tapestry", "leverage", "seamless", "cutting edge",
    "state of the art", "groundbreaking", "unleash", "harness", "elevate",
    "robust", "comprehensive", "dynamic", "streamline", "supercharge",
    "game changer", "testament", "foster", "empower", "holistic",
    "paradigm", "synergy", "myriad", "crucial", "vital", "landscape",
    "navigate", "unlock", "transform", "realm",
]


def clean(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    lines = []
    for line in text.splitlines():
        if re.fullmatch(r"\|?[\s:|-]+\|?", line) and "-" in line:
            continue
        line = re.sub(r"`[^`]*`", "", line)
        line = re.sub(r"https?://\S+", "", line)
        line = re.sub(r"\]\([^)]*\)", "]", line)
        lines.append(line)
    return "\n".join(lines)


def scan(path: Path) -> list[str]:
    problems = []
    for number, line in enumerate(clean(path.read_text(encoding="utf-8")).splitlines(), 1):
        for dash in ("-", "–", "—"):
            if dash in line:
                problems.append(f"{path}:{number}: dash {dash!r} in: {line.strip()}")
        lowered = line.lower()
        for word in BANNED:
            if re.search(rf"\b{re.escape(word)}\b", lowered):
                problems.append(f"{path}:{number}: banned word {word!r} in: {line.strip()}")
    return problems


def main(argv: list[str]) -> int:
    problems: list[str] = []
    for name in argv[1:]:
        problems.extend(scan(Path(name)))
    if problems:
        print("\n".join(problems))
        return 1
    print("prose scan clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
