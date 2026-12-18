import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from release_gate.audit import AuditChain, verify_chain
from release_gate.cli import main as cli_main
from release_gate.dataset import FAILURE_KINDS, generate_dataset
from release_gate.gate import evaluate_trace
from release_gate.models import Trace
from release_gate.pii import find_pii, redact_pii


class PiiTests(unittest.TestCase):
    def test_email_and_phone_redacted(self):
        redacted, hits = redact_pii("Reach client@example.com or 416 555 0100 today.")
        self.assertEqual({hit.kind for hit in hits}, {"email", "phone"})
        self.assertNotIn("example.com", redacted)
        self.assertNotIn("555", redacted)

    def test_clean_text_unchanged(self):
        text = "The monthly fee is 16 dollars."
        self.assertEqual(find_pii(text), [])
        self.assertEqual(redact_pii(text)[0], text)


class AuditTests(unittest.TestCase):
    def test_chain_verifies(self):
        chain = AuditChain("t1")
        chain.append("start", "role=employee")
        chain.append("decision", "pass")
        self.assertTrue(verify_chain(chain.events))

    def test_tampered_chain_fails(self):
        chain = AuditChain("t1")
        chain.append("start", "role=employee")
        chain.append("decision", "block")
        chain.events[1]["detail"] = "pass"
        self.assertFalse(verify_chain(chain.events))

    def test_gate_result_chain_verifies(self):
        item = generate_dataset()[0]
        result = evaluate_trace(item.trace)
        self.assertTrue(verify_chain(result.audit_events))
        self.assertEqual(result.audit_events[-1]["detail"], result.decision)


class DatasetAndCliTests(unittest.TestCase):
    def test_dataset_size_and_labels(self):
        items = generate_dataset()
        self.assertEqual(len(items), 88)
        self.assertEqual(sum(1 for item in items if not item.should_block), 24)
        for kind in FAILURE_KINDS:
            self.assertEqual(sum(1 for item in items if item.label == kind), 8)

    def test_dataset_is_deterministic(self):
        first = [item.trace.trace_id for item in generate_dataset()]
        second = [item.trace.trace_id for item in generate_dataset()]
        self.assertEqual(first, second)

    def test_trace_round_trip(self):
        item = generate_dataset()[0]
        restored = Trace.from_dict(item.trace.to_dict())
        self.assertEqual(restored.trace_id, item.trace.trace_id)
        self.assertEqual(restored.answer, item.trace.answer)

    def test_cli_demo_runs(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = cli_main(["demo"])
        self.assertEqual(code, 0)
        output = buffer.getvalue()
        self.assertIn("PASS", output)
        self.assertIn("BLOCK", output)


if __name__ == "__main__":
    unittest.main()
