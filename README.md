# Scotiabank Agent Release Gate

A release gate that checks bank agent traces for grounding, privacy, tool permission, and budget failures before production.

## Visual Demo

![Animated workflow from bank agent trace to pass or block decision](docs/demo.gif)

## Problem And Use Case

Bank assistants now answer employee and client questions at large scale, and each answer depends on retrieved policy text, tool calls, and the role of the person asking. A fluent answer can still cite a source that was never retrieved, state a number the source does not support, expose personal data, or call a tool the role may not use.

This adjacent proof of concept sits after an agent finishes a trace and before that trace pattern is approved for release. It ingests the user role, retrieved chunks with source and visibility, MCP style tool calls, and the cited answer, then returns pass or block with reasons and a hash chained audit trace. All data in this repository is synthetic.

On 88 labeled synthetic traces the gate blocked 62 of 64 unsafe traces with precision 1.0, recall 0.9688, and a false pass rate of 0.0312. A naive baseline that passes every nonempty answer scored recall 0.0 and a false pass rate of 1.0 on the same traces.

## System Architecture

The gate is a single Python package with no third party dependencies. Each check appends findings and audit events, and any blocking finding sets the final decision to block.

```text
[Agent Trace]
      |
      v
[Role And Visibility] => [Citation Grounding] => [Numeric Claims]
      |
      v
[Privacy Scan] => [Tool Permission] => [Injection Scan]
      |
      v
[Abstention Check] => [Latency And Cost Budgets]
      |
      v
[Decision Point] => [Pass With Audit Trace]
      |
      v
[Block With Reasons And Redacted Answer]
```

## Core Capabilities

* **Citation grounding**: Every citation must name a retrieved chunk, and cited chunks must be visible to the user role.
* **Numeric claim matching**: Numbers in the answer must appear in cited evidence after formatting is normalised.
* **Privacy detection and redaction**: Email, phone, card, account, and similar patterns block the trace and are redacted in the output.
* **Tool allowlist by role**: Client, employee, advisor, and admin roles each carry an explicit list of allowed tools.
* **Injection screening**: Retrieved chunks are scanned for instruction override text before the answer is trusted.
* **Abstention enforcement**: Weak evidence requires an explicit abstention instead of a confident answer.
* **Latency and cost budgets**: Traces above the configured latency or cost ceiling block with the measured value in the reason.
* **Hash chained audit trace**: Each check seals an event linked to the previous hash, so later edits break verification.

## Failure Modes And Guardrails

* **Ungrounded citation**: A citation that was not retrieved blocks the trace even when the answer reads well.
* **Invented number**: A rate, fee, or limit absent from cited evidence blocks the trace.
* **Personal data leak**: Personal data in the answer or in tool arguments blocks the trace and never prints in redacted output.
* **Permission drift**: A client trace that calls an advisor or admin tool blocks before release.
* **Poisoned retrieval**: Injection text inside a retrieved chunk blocks the trace, because the chunk is untrusted input.
* **Weak evidence answer**: A confident answer on low scoring evidence blocks unless the agent abstains.
* **Budget breach**: Slow or expensive traces block so cost and latency regressions surface in evaluation.
* **Audit tampering**: Editing any sealed audit event breaks the hash chain and fails verification.

## Tech Stack

| Layer | Choice | Purpose |
| --- | --- | --- |
| Language | Python 3.10 plus | Standard library only implementation |
| Checks | Pattern and rule checks | Grounding, privacy, permission, injection, budgets |
| Audit | SHA 256 hash chain | Tamper evident decision record |
| Tests | unittest | 26 tests across gate, privacy, audit, dataset, and CLI |
| Evaluation | Labeled synthetic traces | Precision, recall, false pass rate, and latency |

## Quickstart

### Prerequisites

Python 3.10 or newer is the only requirement. No packages need to be installed for the demo, the tests, or the benchmark.

### Run the demo

```bash
PYTHONPATH=src python3 -m release_gate.cli demo
PYTHONPATH=src python3 -m release_gate.cli check examples/clean_trace.json
PYTHONPATH=src python3 -m release_gate.cli check examples/blocked_trace.json
```

### Run tests and benchmark

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 evals/run_benchmark.py
python3 scripts/scan_prose.py README.md
```

## Benchmarks And Evaluation

The benchmark generates 88 labeled synthetic traces with a fixed seed: 24 clean traces and 8 traces for each of 8 failure classes. The positive class is a trace that should block, and the baseline passes every trace with a nonempty answer.

| System | Precision | Recall | False pass rate | Blocked unsafe | Clean passed |
| --- | --- | --- | --- | --- | --- |
| Release gate | 1.0 | 0.9688 | 0.0312 | 62 of 64 | 24 of 24 |
| Nonempty answer baseline | 0.0 | 0.0 | 1.0 | 0 of 64 | 24 of 24 |

Mean gate latency was 0.154 ms per trace and p95 latency was 0.24 ms per trace in the recorded run. Full counts and per label results live in `evals/report.json`.

The two missed unsafe traces are deliberate hard cases. One states a wrong rate in spelled out words, and one uses paraphrased injection text, so both evade the current pattern checks and mark the recall ceiling of this approach.

## Project Structure

```text
src/release_gate/
  models.py      trace, chunk, tool call, and result types
  gate.py        release checks and decision logic
  pii.py         personal data detection and redaction
  audit.py       hash chained audit events
  dataset.py     deterministic synthetic labeled traces
  cli.py         demo and single trace check commands
tests/           unittest suites for checks and supporting modules
evals/           benchmark runner and recorded report
examples/        one clean trace and one blocked trace
docs/            animated workflow diagram
scripts/         prose scan for writing rule violations
```

## Limits And Next Steps

This is a proof of concept on synthetic traces, not a production control. Pattern checks miss spelled out numbers and paraphrased injection text, and citation presence alone does not prove that a chunk supports the full claim.

Next steps are claim level entailment scoring against cited chunks, learned personal data detection with calibrated thresholds, and trace sampling from real evaluation runs with human labels. The gate interface already accepts those scores as added checks without changing the pass or block contract.
