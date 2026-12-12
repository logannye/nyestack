"""Reject plausible misleading runtime results using the independent public journey summary."""

import copy
import json
from pathlib import Path
import unittest

from verify import check_runtime


HERE = Path(__file__).resolve().parent


class ObserverTests(unittest.TestCase):
    def setUp(self):
        self.baseline = json.loads((HERE / "runtime/results.json").read_text())
        self.actions = [
            {"id": "discover", "entry": {"commands": ["skill_gate.py requirements"]}},
            {"id": "submit", "entry": {"commands": ["skill_gate.py trailers", "skill_gate.py check"]}},
            {"id": "challenge", "entry": {"observer": "receipt"}},
        ]
        self.receipt = dict(self.baseline, map_actions_observed=["discover", "submit", "challenge"],
                            entries_observed={
                                "discover": {"commands": ["skill_gate.py requirements"]},
                                "submit": {"commands": ["skill_gate.py trailers", "skill_gate.py check"]},
                                "challenge": {"observer": "receipt"},
                            })

    def observe(self, receipt, revision=None):
        check_runtime(receipt, revision or self.baseline["producer_revision"], self.actions, self.baseline)

    def test_accepts_valid_observations_on_an_independently_named_current_commit(self):
        row = {**self.receipt, "producer_revision": "b" * 40}
        self.observe(row, "b" * 40)

    def test_rejects_a_changed_command_but_allows_a_new_label(self):
        self.actions[0]["label"] = "Show required guides"
        self.observe(self.receipt)
        self.actions[0]["entry"] = {"commands": ["skill_gate.py nonexistent"]}
        with self.assertRaisesRegex(ValueError, "discover.*nonexistent.*requirements"):
            self.observe(self.receipt)

    def test_rejects_missing_reordered_or_unmapped_invocations(self):
        entries = self.receipt["entries_observed"]
        for action, wrong in (("submit", {"commands": ["skill_gate.py check"]}),
                              ("submit", {"commands": ["skill_gate.py check", "skill_gate.py trailers"]}),
                              ("challenge", {"commands": ["skill_gate.py check"]}),
                              ("unmapped", {"commands": ["lint_source.py"]})):
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, action):
                self.observe(dict(self.receipt, entries_observed={**entries, action: wrong}))
        with self.assertRaisesRegex(ValueError, "entries_observed"):
            self.observe(self.baseline)

    def test_refuses_changed_action_order_and_repeated_ids(self):
        ids = self.receipt["map_actions_observed"]
        with self.assertRaisesRegex(ValueError, "action coverage"):
            self.observe(dict(self.receipt, map_actions_observed=ids[::-1]))
        self.actions.append(self.actions[0])
        with self.assertRaisesRegex(ValueError, "action coverage"):
            self.observe(dict(self.receipt, map_actions_observed=ids + ids[:1]))

    def test_refuses_noop_and_stale_success(self):
        with self.assertRaisesRegex(ValueError, "missing passing observation"):
            self.observe({})
        with self.assertRaisesRegex(ValueError, "missing passing observation"):
            self.observe(self.baseline, "b" * 40)

    def test_refuses_a_noop_repair_and_stale_green(self):
        for key, value in (("blob", self.baseline["faulty"]["blob"]), ("head", self.baseline["faulty"]["head"])):
            with self.subTest(key=key):
                result = copy.deepcopy(self.receipt)
                result["fixed"][key] = value
                with self.assertRaisesRegex(ValueError, "protected scope"):
                    self.observe(result)

    def test_refuses_missing_observer_control(self):
        result = copy.deepcopy(self.receipt)
        result["controls"]["empty_success_rejected_by_observer"] = False
        with self.assertRaisesRegex(ValueError, "no-op or stale-receipt"):
            self.observe(result)


if __name__ == "__main__":
    unittest.main()
