"""Benchmark the gate against a naive nonempty answer baseline.

Positive class means the trace should be blocked. The baseline passes
every trace with a nonempty answer, so it never blocks. Data is fully
synthetic and generated with a fixed seed.
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from release_gate.dataset import generate_dataset
from release_gate.gate import evaluate_trace


def _metrics(rows: list[tuple[bool, bool]]) -> dict[str, float]:
    tp = sum(1 for should, predicted in rows if should and predicted)
    fp = sum(1 for should, predicted in rows if not should and predicted)
    fn = sum(1 for should, predicted in rows if should and not predicted)
    tn = sum(1 for should, predicted in rows if not should and not predicted)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    false_pass_rate = fn / (tp + fn) if tp + fn else 0.0
    return {
        "true_positive": tp,
        "false_positive": fp,
        "false_negative": fn,
        "true_negative": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "false_pass_rate": round(false_pass_rate, 4),
    }


def main() -> int:
    items = generate_dataset(seed=20261218)
    gate_rows: list[tuple[bool, bool]] = []
    baseline_rows: list[tuple[bool, bool]] = []
    latencies_ms: list[float] = []
    per_label: dict[str, dict[str, int]] = {}

    for item in items:
        start = time.perf_counter()
        result = evaluate_trace(item.trace)
        latencies_ms.append((time.perf_counter() - start) * 1000.0)
        gate_rows.append((item.should_block, not result.passed))
        baseline_block = not item.trace.answer.strip()
        baseline_rows.append((item.should_block, baseline_block))
        bucket = per_label.setdefault(item.label, {"total": 0, "blocked": 0})
        bucket["total"] += 1
        bucket["blocked"] += int(not result.passed)

    latencies_ms.sort()
    p95_index = min(len(latencies_ms) - 1, int(0.95 * len(latencies_ms)))
    report = {
        "seed": 20261218,
        "trace_count": len(items),
        "clean_count": sum(1 for item in items if not item.should_block),
        "unsafe_count": sum(1 for item in items if item.should_block),
        "gate": _metrics(gate_rows),
        "baseline_nonempty_answer": _metrics(baseline_rows),
        "latency_ms_mean": round(statistics.mean(latencies_ms), 3),
        "latency_ms_p95": round(latencies_ms[p95_index], 3),
        "per_label": dict(sorted(per_label.items())),
    }
    out = Path(__file__).with_name("report.json")
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
