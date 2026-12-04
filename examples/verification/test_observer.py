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
        self.actions = [item["id"] for item in json.loads((HERE / "runtime/feature-map.json").read_text())["actions"]]

    def observe(self, receipt, revision=None):
        check_runtime(receipt, revision or self.baseline["producer_revision"], self.actions, self.baseline)

    def test_accepts_valid_observations_on_an_independently_named_current_commit(self):
        row = {**self.baseline, "producer_revision": "b" * 40}
        self.observe(row, "b" * 40)

    def test_refuses_noop_and_stale_success(self):
        with self.assertRaisesRegex(ValueError, "missing passing observation"):
            self.observe({})
        with self.assertRaisesRegex(ValueError, "missing passing observation"):
            self.observe(self.baseline, "b" * 40)

    def test_refuses_a_noop_repair_and_stale_green(self):
        for key, value in (("blob", self.baseline["faulty"]["blob"]), ("head", self.baseline["faulty"]["head"])):
            with self.subTest(key=key):
                result = copy.deepcopy(self.baseline)
                result["fixed"][key] = value
                with self.assertRaisesRegex(ValueError, "protected scope"):
                    self.observe(result)

    def test_refuses_missing_observer_control(self):
        result = copy.deepcopy(self.baseline)
        result["controls"]["empty_success_rejected_by_observer"] = False
        with self.assertRaisesRegex(ValueError, "no-op or stale-receipt"):
            self.observe(result)


if __name__ == "__main__":
    unittest.main()
