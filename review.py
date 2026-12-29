"""Simulador offline de revisão humana de automações fictícias."""
import argparse
import json
from pathlib import Path
import sys

MAX_STEPS = 5
MAX_ATTEMPTS = 3
BUDGET_MS = 1000
ALLOWED = {"validate_record", "normalize_field", "compare_records"}
STATUSES = {"ok", "transient", "invalid"}

def exact_fields(obj, fields):
    return isinstance(obj, dict) and set(obj) == set(fields)

def ident(value):
    return isinstance(value, str) and 1 <= len(value) <= 60 and all(
        c.isascii() and (c.isalnum() or c in "_-") for c in value
    )

def evaluate(plan):
    trace = []
    spent = 0

    def result(reason, status="BLOCKED"):
        return {
            "status": status, "reason": reason, "simulated_ms": spent,
            "trace": trace, "executed_external_action": False,
        }

    if not exact_fields(plan, {"record_id", "steps"}) or not ident(plan["record_id"]):
        return result("invalid_plan")
    steps = plan["steps"]
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        return result("step_limit")
    seen_steps, seen_evidence = set(), set()
    # Validação integral antes de processar o roteiro. Texto não é instrução.
    for step in steps:
        if not exact_fields(step, {"id", "operation", "attempts"}) or not ident(step["id"]):
            return result("invalid_step")
        if step["id"] in seen_steps:
            return result("duplicate_step")
        seen_steps.add(step["id"])
        if not isinstance(step["operation"], str) or step["operation"] not in ALLOWED:
            return result("operation_not_allowed")
        attempts = step["attempts"]
        if not isinstance(attempts, list) or not 1 <= len(attempts) <= MAX_ATTEMPTS:
            return result("attempt_limit")
        for attempt in attempts:
            if not exact_fields(attempt, {"status", "duration_ms", "evidence"}):
                return result("invalid_attempt")
            status, duration = attempt["status"], attempt["duration_ms"]
            if not isinstance(status, str) or status not in STATUSES or type(duration) is not int or not 1 <= duration <= BUDGET_MS:
                return result("invalid_attempt")
            ev = attempt["evidence"]
            if status != "ok":
                if ev is not None:
                    return result("unexpected_evidence")
                continue
            if not exact_fields(ev, {"id", "record_id", "operation", "verified"}):
                return result("missing_evidence")
            if not ident(ev["id"]) or ev["id"] in seen_evidence:
                return result("duplicate_or_invalid_evidence")
            if ev["record_id"] != plan["record_id"] or ev["operation"] != step["operation"] or ev["verified"] is not True:
                return result("evidence_mismatch")
            seen_evidence.add(ev["id"])

    for step in steps:
        for i, attempt in enumerate(step["attempts"], 1):
            if spent + attempt["duration_ms"] > BUDGET_MS:
                return result("simulated_deadline")
            spent += attempt["duration_ms"]
            trace.append({"step": step["id"], "attempt": i,
                          "status": attempt["status"],
                          "evidence": attempt["evidence"]["id"] if attempt["status"] == "ok" else None})
            if attempt["status"] == "invalid":
                return result("permanent_failure")
            if attempt["status"] == "ok":
                break
        else:
            return result("retries_exhausted")
    return result("explicit_human_review_required", "REVIEW_REQUIRED")

def reject_duplicates(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate_json_key")
        result[k] = v
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        with args.fixture.open("rb") as f:
            raw = f.read(65537)
        if len(raw) > 65536:
            raise ValueError("input_size_limit")
        plan = json.loads(raw.decode("utf-8"), object_pairs_hook=reject_duplicates)
    except (OSError, UnicodeError, ValueError, RecursionError):
        print(json.dumps({"status": "BLOCKED", "reason": "invalid_input",
                          "executed_external_action": False}))
        return 2
    output = evaluate(plan)
    print(json.dumps(output, sort_keys=True, ensure_ascii=True))
    return 0 if output["status"] == "REVIEW_REQUIRED" else 2

if __name__ == "__main__":
    sys.exit(main())
