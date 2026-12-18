"""Command line demo for the release gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .dataset import generate_dataset
from .gate import evaluate_trace
from .models import Trace


def _print_result(result) -> None:
    print(f"trace {result.trace_id}: {result.decision.upper()}")
    for finding in result.findings:
        print(f"  block [{finding.check}] {finding.reason}")
    if not result.findings:
        print("  all checks passed")
    print(f"  redacted answer: {result.redacted_answer}")
    print(f"  audit events: {len(result.audit_events)}")
    print(f"  audit head: {result.audit_events[-1]['hash'][:16]}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="release-gate")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("demo", help="run one clean and one blocked synthetic trace")
    check = subparsers.add_parser("check", help="check one trace JSON file")
    check.add_argument("path")
    args = parser.parse_args(argv)

    if args.command == "demo":
        items = generate_dataset()
        clean = next(item for item in items if not item.should_block)
        blocked = next(item for item in items if item.label == "pii_leak")
        _print_result(evaluate_trace(clean.trace))
        _print_result(evaluate_trace(blocked.trace))
        return 0

    data = json.loads(Path(args.path).read_text(encoding="utf-8"))
    result = evaluate_trace(Trace.from_dict(data))
    _print_result(result)
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
