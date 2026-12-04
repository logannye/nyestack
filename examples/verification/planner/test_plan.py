"""Exercise scope selection and examples that a changed-path-only selector would incorrectly classify."""

import json
from pathlib import Path
import unittest

from plan import example, plan

POLICY = json.loads(Path(__file__).with_name("policy.json").read_text())


class PlannerTests(unittest.TestCase):

    def setUp(self):
        self.base, self.a, self.b = example()

    def probe(self, delta, extra=()):
        return plan(POLICY, self.base, {**self.base, **delta}, extra)

    def test_composition(self):
        self.assertEqual(self.probe(self.a)["integration"], ["baseline"])
        self.assertEqual(self.probe(self.b)["status"], "planned")
        self.assertIn("real-adapter-stale-commit", self.probe(self.b)["integration"])
        combined = self.probe({**self.a, **self.b})
        self.assertEqual(combined["holds"], ["unregistered entry: entry_repair.run"])
        diagnostic = combined["diagnostics"][0]
        self.assertEqual((diagnostic["rule"], diagnostic["path"], diagnostic["line"], diagnostic["column"]),
                         ("NYE-WRITER-001", "src/entry_repair.py", 2, 19))
        self.assertEqual(diagnostic["observed"], "entry_repair.run -> helper.step -> store.publish")
        self.assertTrue(all(diagnostic[key] for key in ("why", "repair", "recheck")))
        self.assertIn("verify-protocol", combined["guides"])
        self.assertIn("fence-signal-and-coverage", combined["rollout"])

    def test_removal(self):
        r = self.probe({"src/entry_api.py": "def run(): return 0"})
        self.assertIn("verify-protocol", r["guides"])
        self.assertEqual([v["tree"] for v in r["reasons"]], ["base"])

    def test_editorial(self):
        r = self.probe({"docs/help.md": "Mention obsolete grants"}, ["review-readability"])
        self.assertEqual(r["guides"], ["review-readability"])
        self.assertEqual(r["integration"], ["baseline"])
        self.assertEqual(r["rollout"], [])

    def test_facts_discovered_after_dispatch(self):
        guide = plan(POLICY, self.base, self.base, ["verify-protocol"])
        self.assertEqual(guide["integration"], ["baseline"])
        bound = plan(POLICY, self.base, self.base, assigned_guarantees=["LEASE-01"])
        self.assertIn("bounded-protocol", bound["integration"])
        self.assertIn("monitor-assumptions", bound["guides"])
        self.assertIn("fence-signal-and-coverage", bound["rollout"])
        self.assertEqual(plan(POLICY, self.base, self.base, assigned_guarantees=["typo"])["status"], "hold")

    def test_unknown_and_unregistered(self):
        for delta in ({"src/helper.py": "def step(): return dispatch(runtime_name)"},
                      {"src/helper.py": "from ghost import fn\ndef step(): return fn()"},
                      {"src/entry_ops.py": "from store import publish\ndef run(): return publish()"},
                      {"scripts/new_writer.rb": "publish"}):
            with self.subTest(paths=list(delta)):
                self.assertEqual(self.probe(delta)["status"], "hold")

    def test_repair_of_an_existing_unapproved_root(self):
        old = {**self.base, **self.a, **self.b}
        r = plan(POLICY, old, self.base)
        self.assertEqual(r["status"], "planned")
        self.assertIn("bounded-protocol", r["integration"])


if __name__ == "__main__":
    unittest.main()
