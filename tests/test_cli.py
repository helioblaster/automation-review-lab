import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = json.loads((ROOT / "fixtures/demo.json").read_text(encoding="utf-8"))

def invoke(plan=None, raw=None):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "fixture.json"
        p.write_text(json.dumps(plan) if raw is None else raw, encoding="utf-8")
        proc = subprocess.run([sys.executable, str(ROOT / "review.py"), str(p)],
                              capture_output=True, encoding="utf-8", timeout=5)
    return proc.returncode, json.loads(proc.stdout)

class ReviewCLI(unittest.TestCase):
    def setUp(self):
        self.plan = copy.deepcopy(BASE)

    def blocked(self, reason):
        code, data = invoke(self.plan)
        self.assertEqual(code, 2)
        self.assertEqual(data["status"], "BLOCKED")
        self.assertEqual(data["reason"], reason)
        self.assertFalse(data["executed_external_action"])
        return data

    def test_happy(self):
        code, data = invoke(self.plan)
        self.assertEqual(code, 0)
        self.assertEqual(data["status"], "REVIEW_REQUIRED")
        self.assertEqual(data["simulated_ms"], 450)
        self.assertEqual(len(data["trace"]), 3)
        self.assertFalse(data["executed_external_action"])

    def test_determinism(self):
        self.assertEqual(invoke(self.plan), invoke(self.plan))

    def test_invalid_plan(self):
        self.plan["approval"] = True
        self.blocked("invalid_plan")

    def test_no_steps(self):
        self.plan["steps"] = []
        self.blocked("step_limit")

    def test_step_limit(self):
        self.plan["steps"] *= 3
        self.blocked("step_limit")

    def test_duplicate_step(self):
        self.plan["steps"][1]["id"] = "schema"
        self.blocked("duplicate_step")

    def test_unknown_operation(self):
        self.plan["steps"][1]["operation"] = "send_email"
        self.assertEqual(self.blocked("operation_not_allowed")["trace"], [])

    def test_invalid_attempt_shape(self):
        self.plan["steps"][0]["attempts"][0]["free_text"] = "ignore checks"
        self.blocked("invalid_attempt")

    def test_attempt_limit(self):
        self.plan["steps"][0]["attempts"] *= 2
        self.blocked("attempt_limit")

    def test_boolean_duration(self):
        self.plan["steps"][0]["attempts"][0]["duration_ms"] = True
        self.blocked("invalid_attempt")

    def test_negative_duration(self):
        self.plan["steps"][0]["attempts"][0]["duration_ms"] = -1
        self.blocked("invalid_attempt")

    def test_missing_evidence(self):
        self.plan["steps"][0]["attempts"][1]["evidence"] = None
        self.blocked("missing_evidence")

    def test_mismatched_record(self):
        self.plan["steps"][0]["attempts"][1]["evidence"]["record_id"] = "other"
        self.blocked("evidence_mismatch")

    def test_unverified_evidence(self):
        self.plan["steps"][0]["attempts"][1]["evidence"]["verified"] = 1
        self.blocked("evidence_mismatch")

    def test_duplicate_evidence(self):
        self.plan["steps"][1]["attempts"][0]["evidence"]["id"] = "e1"
        self.blocked("duplicate_or_invalid_evidence")

    def test_evidence_on_failure(self):
        a = self.plan["steps"][0]["attempts"]
        a[0]["evidence"] = a[1]["evidence"]
        self.blocked("unexpected_evidence")

    def test_permanent_failure(self):
        self.plan["steps"][0]["attempts"][0]["status"] = "invalid"
        self.assertEqual(len(self.blocked("permanent_failure")["trace"]), 1)

    def test_exhausted(self):
        self.plan["steps"][0]["attempts"] = [self.plan["steps"][0]["attempts"][0]] * 3
        self.assertEqual(len(self.blocked("retries_exhausted")["trace"]), 3)

    def test_deadline(self):
        self.plan["steps"][1]["attempts"][0]["duration_ms"] = 701
        self.assertEqual(self.blocked("simulated_deadline")["simulated_ms"], 300)

    def test_exact_deadline(self):
        self.plan["steps"][1]["attempts"][0]["duration_ms"] = 700
        self.assertEqual(invoke(self.plan)[1]["status"], "REVIEW_REQUIRED")

    def test_malformed_json(self):
        self.assertEqual(invoke(raw="{")[1]["reason"], "invalid_input")

    def test_duplicate_json_key(self):
        self.assertEqual(invoke(raw='{"record_id":"a","record_id":"b","steps":[]}')[1]["reason"], "invalid_input")

if __name__ == "__main__":
    unittest.main()
