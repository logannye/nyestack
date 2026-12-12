"""Compare coverage and replay separately and together over the same observations."""

from copy import deepcopy
from itertools import permutations
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
TRY = SKILLS / "engineering-mode/scripts/try_specialists.py"
GATE = run_path(str(TRY))["GATE"]
COMPOSE = GATE["composition"]()
SYSTEMS = COMPOSE["SYSTEMS"]
REPLAY = SYSTEMS["specialist"]("verify-incremental-computation")
SOURCE = SYSTEMS["specialist"]("reconcile-data")


def joint(rule, facts):
    COMPOSE["validate_rule"](rule, "trial", GATE)
    return COMPOSE["check_facts"](GATE, {"rule": rule}, facts, {}, {})


class PublicationTests(unittest.TestCase):
    def test_opposing_failures_and_installed_example(self):
        output = subprocess.check_output([sys.executable, "-IB", TRY, "derived-view", "--inputs"])
        data = json.loads(output)["derived-view"]
        rule = data["rule"]
        self.assertEqual(data["allowed"], joint(rule, data["allowed_facts"]))
        self.assertIn("missing policy.expected", data["missing_source"])
        self.assertIn("facts.views[0]", data["wrong_prefix"])
        damaged = data["adverse_facts"]["missing_source"]
        early = data["adverse_facts"]["wrong_prefix"]
        # A rebuild agrees with damaged input. Correct source coverage permits a premature update.
        REPLAY["check"]({"snapshot": damaged["snapshot"], "cuts": rule["cuts"]}, damaged)
        SOURCE["check"](rule["source"], {k: early[k] for k in ("snapshot", "events")})
        for facts in (damaged, early):
            with self.assertRaises(ValueError):
                joint(rule, facts)
        with self.assertRaisesRegex(ValueError, "exactly"):
            joint(rule, {**damaged, "source_events": early["events"]})

    def test_every_order_with_corrections_and_delete(self):
        source = [["a", 1, 5], ["a", 2, 4], ["b", 1, 3], ["b", 2, 4], ["c", 1, 7], ["c", 2, None]]
        rule = {"kind": "derived-view", "cuts": [6],
                "source": {"snapshot": "v", "allow_retries": False, "expected": source}}
        expected = [source[3], source[1]]
        wrong = hidden = total = 0
        for events in permutations(source):
            total += 1
            facts = {"snapshot": "v", "events": list(events),
                     "views": [{"after": 6, "rows": expected}]}
            self.assertEqual(joint(rule, facts)["replay"]["final_rows"], 2)
            # Faulty last-arrival logic can preserve both row count and total.
            last = {}
            for row in events:
                last[row[0]] = row
            rows = [row for row in last.values() if row[2] is not None]
            if sorted(rows) != sorted(expected):
                wrong += 1
                hidden += len(rows) == 2 and sum(r[2] for r in rows) == 8
                with self.assertRaisesRegex(ValueError, "facts.views"):
                    joint(rule, {**facts, "views": [{"after": 6, "rows": rows}]})
        self.assertEqual((total, wrong, hidden), (720, 630, 90))

    def test_retry_before_final_publication_and_empty_view(self):
        row = ["a", 2, "value"]
        deletion = ["a", 3, None]
        rule = {"kind": "derived-view", "cuts": [0, 1, 3],
                "source": {"snapshot": "s", "expected": [deletion, row], "allow_retries": True}}
        facts = {"snapshot": "s", "events": [row, deletion, row],
                 "views": [{"after": 0, "rows": []}, {"after": 1, "rows": [row]}, {"after": 3, "rows": []}]}
        self.assertEqual(joint(rule, facts)["coverage"]["retries"], 1)
        empty = {**rule, "cuts": [0], "source": {**rule["source"], "expected": []}}
        joint(empty, {"snapshot": "s", "events": [], "views": facts["views"][:1]})
        for bad in ({**empty, "cuts": [1]}, {**rule, "cuts": [1]},
                    {**rule, "source": {**rule["source"], "allow_retries": False}}):
            with self.assertRaisesRegex(ValueError, "derived-view.cuts"):
                joint(bad, facts)

    def test_each_promised_cut_matters(self):
        policy, good, bad = REPLAY["example"]()
        original = deepcopy((policy, good))
        check = REPLAY["check"]
        check(policy, good)
        self.assertEqual(good["views"][-1], bad["views"][-1])
        with self.assertRaisesRegex(ValueError, r"facts.views\[1\]"):
            check(policy, bad)
        for cuts in (None, [], [True, 4], [-1, 4], [0, 2, 2, 4], [3, 1], [4097], list(range(65))):
            with self.assertRaises(ValueError):
                REPLAY["validate"]({**policy, "cuts": cuts})
        for changes in ({"events": good["events"][:-1]}, {"snapshot": "stale"},
                        {"views": good["views"][1:]}, {"override": "pass"}):
            with self.assertRaises(ValueError):
                check(policy, {**good, **changes})
        for change in ({"after": True}, {"after": 1.0}, {"extra": 1}, {"rows": []},
                       {"rows": [["a", 1, None]]}, {"rows": [["a", 1, 5]] * 2}):
            altered = deepcopy(good)
            altered["views"][0].update(change)
            with self.assertRaises(ValueError):
                check(policy, altered)
        self.assertEqual((policy, good), original)

    def test_identity_and_row_domain_agree(self):
        for row in (["x", True, 0], ["x", 0, 0], ["x", 1, True], ["x", 1.0, 0],
                    ["x", 1, 0.0], ["x", 1, []], [[], 1, 2], ["x", 1, 2**63],
                    [" x", 2, 2], ["x", 2**63, 0], ["x", 1, ""], ["x", 1], {}):
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    SOURCE["validate"]({"snapshot": "v", "expected": [row], "allow_retries": True})
                with self.assertRaises(ValueError):
                    REPLAY["check"]({"snapshot": "v", "cuts": [1]},
                                    {"snapshot": "v", "events": [row], "views": [{"after": 1, "rows": []}]})
        with self.assertRaisesRegex(ValueError, "conflicting"):
            REPLAY["check"]({"snapshot": "v", "cuts": [2]},
                            {"snapshot": "v", "events": [["x", 1, None], ["x", 1, 0]],
                             "views": [{"after": 2, "rows": []}]})
