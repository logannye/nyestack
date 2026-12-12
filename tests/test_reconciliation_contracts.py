"""Check source coverage independently of the destination's own counts or final view."""

from collections import Counter
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import unittest


MODULE = run_path(str(Path(__file__).resolve().parents[1] / "skills/reconcile-data/scripts/check.py"))
check, validate = MODULE["check"], MODULE["validate"]


class ReconciliationTests(unittest.TestCase):
    def test_compensating_retries_hide_two_corrections(self):
        policy, good, bad = MODULE["example"]()
        before = deepcopy((policy, good, bad))
        self.assertEqual(len(bad["events"]), len(policy["expected"]))
        tally = check(policy, good)
        self.assertEqual(tally, {"expected": 4, "delivered": 5, "retries": 1, "deletions": 0})
        self.assertEqual(json.loads(json.dumps(tally)), tally)
        with self.assertRaisesRegex(ValueError, r"missing policy.expected\[1\]"):
            check(policy, bad)
        self.assertEqual(before, (policy, good, bad))

    def test_short_deliveries_against_multiset_oracle(self):
        # Include a deletion, a foreign identity and a conflicting value.
        rows = [["x", 1, "9"], ["x", 2, None], ["y", 1, 0], ["z", 1, 0], ["x", 1, 9]]
        required = Counter(map(tuple, rows[:3]))
        for allow, expected_passes in [(False, 6), (True, 42)]:
            policy = {"snapshot": "s", "expected": rows[:3], "allow_retries": allow}
            passed = 0
            for size in range(5):
                for stream in product(rows, repeat=size):
                    actual = Counter(map(tuple, stream))
                    eligible = actual.keys() == required.keys() if allow else actual == required
                    facts = {"snapshot": "s", "events": list(stream)}
                    if eligible:
                        tally = check(policy, facts)
                        self.assertEqual((tally["deletions"], tally["retries"]), (1, size - 3))
                        passed += 1
                    else:
                        with self.assertRaises(ValueError, msg=stream):
                            check(policy, facts)
            self.assertEqual(passed, expected_passes)

    def test_immutable_manifest_and_delivery_diagnostics(self):
        row = ["private-key", 4, "original-secret"]
        policy = {"snapshot": "s", "expected": [row], "allow_retries": True}
        facts = {"snapshot": "s", "events": [row]}
        for replacement in (row, [*row[:2], None]):
            with self.assertRaisesRegex(ValueError, r"policy.expected\[1\]"):
                validate({**policy, "expected": [row, replacement]})
        for extra, reason in [(["private-key", 4, "new-secret"], "conflicts"),
                              (["private-key", 5, None], "unexpected")]:
            with self.assertRaisesRegex(ValueError, r"facts.events\[1\].*" + reason) as problem:
                check(policy, {**facts, "events": [row, extra]})
            for sensitive in ("private-key", "original-secret", "new-secret"):
                self.assertNotIn(sensitive, str(problem.exception))
        with self.assertRaisesRegex(ValueError, "duplicate delivery"):
            check({**policy, "allow_retries": False}, {**facts, "events": [row, row]})
        with self.assertRaisesRegex(ValueError, "facts.snapshot"):
            check(policy, {**facts, "snapshot": "next"})

    def test_zero_and_limit_boundaries(self):
        policy = {"snapshot": "s", "expected": [], "allow_retries": True}
        facts = {"snapshot": "s", "events": []}
        self.assertEqual(check(policy, facts)["expected"], 0)
        rows = [["x" * 128, i, i] for i in range(1, 4094)]
        rows.extend([["x", 1, -(2**63)], ["x", 2, 2**63 - 1], ["x", 2**63 - 1, "v" * 128]])
        check({**policy, "expected": rows}, {**facts, "events": rows[::-1]})
        with self.assertRaisesRegex(ValueError, "4096"):
            validate({**policy, "expected": rows + [["end", 1, 0]]})
        with self.assertRaisesRegex(ValueError, "4096"):
            check({**policy, "expected": rows}, {**facts, "events": rows + rows[:1]})

    def test_malformed_inputs_are_never_normalized(self):
        policy, good, _ = MODULE["example"]()
        for malformed in (None, [], False, {}, 1, "s", {"snapshot": "s"}):
            with self.assertRaises(ValueError):
                validate(malformed)
            with self.assertRaises(ValueError):
                check(policy, malformed)
        for field, value in [("extra", True), ("allow_retries", 1), ("snapshot", []), ("expected", {})]:
            with self.assertRaises(ValueError):
                validate({**policy, field: value})
        for field, value in [("extra", 3), ("snapshot", {}), ("events", None)]:
            with self.assertRaises(ValueError):
                check(policy, {**good, field: value})
        invalid_text = ["", " x", "x ", "x\ny", "x" * 129]
        bad_rows = [[], ["x", 1], ["x", 1, 1, 1], {}, None]
        bad_rows.extend([k, 1, 1] for k in invalid_text + [None, True, 1, [], {}])
        bad_rows.extend(["x", v, 1] for v in (0, -1, 2**63, True, 1.0, None, [], {}))
        bad_rows.extend(["x", 1, p] for p in invalid_text + [True, 1.0, 2**63, -(2**63) - 1, [], {}])
        for row in bad_rows:
            with self.assertRaisesRegex(ValueError, r"policy.expected\[0\]"):
                validate({**policy, "expected": [row]})
            with self.assertRaisesRegex(ValueError, r"facts.events\[0\]"):
                check(policy, {**good, "events": [row]})


if __name__ == "__main__":
    unittest.main()
