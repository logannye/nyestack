"""Public review history commands, with the reviewer's pins held outside the edited evidence."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/audit-paper-claims"


class ReviewHistory(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "study"
        shutil.copytree(SKILL / "examples", self.root)
        self.study = self.read("study.json")
        self.history = self.read("history.json")
        self.events = self.history["events"]
        self.review = self.read("review-with-history.json")
        self.pin = self.review["claims"]["table"]

    def read(self, name):
        return json.loads((self.root / name).read_text())

    def run_cli(self, code=0, *, check=False, previous=False, history=True):
        for name, data in [("study", self.study), ("log", self.history), ("current", self.review)]:
            (self.root / f"{name}.json").write_text(json.dumps(data, sort_keys=True))
        args = ["check", "study.json", "current.json"] if check else ["inspect", "study.json"]
        if history:
            args.extend(["--history", "log.json"])
        if previous:
            args.extend(["--previous", "review-with-history.json"])
        process = subprocess.run([sys.executable, "-IB", SKILL / "scripts/check_research.py", *args],
                                 cwd=self.root, capture_output=True, text=True)
        self.assertEqual(process.returncode, code, process.stderr + process.stdout)
        return process.stderr if code == 2 else json.loads(process.stdout)

    def pin_log(self):
        encoded = json.dumps(["review-history-v1", self.events], sort_keys=True, separators=(",", ":"))
        self.review["history"] = dict(length=len(self.events), sha256=hashlib.sha256(encoded.encode()).hexdigest())

    def test_pinned_correction_round_trip_and_opt_in(self):
        self.assertEqual(self.run_cli()["status"], "unreviewed")
        checked = self.run_cli(check=True, previous=True)
        self.assertEqual(checked["status"], "current")
        self.assertEqual(checked["history"]["assignments"]["weights"]["state"], "narrow")
        self.assertEqual(checked["comparisons"]["tasks"]["difference"], "-1/6")
        self.assertIn("history", self.run_cli(2, check=True, history=False))
        self.review.pop("history")
        self.assertIn("history", self.run_cli(2, check=True))
        self.assertEqual(self.run_cli(check=True, history=False)["status"], "current")

    def test_assignment_objection_and_reply_each_hold_the_abstract(self):
        complete = self.events[:]
        for n, state in [(1, "assigned"), (2, "refute"), (3, "responded")]:
            self.events[:] = complete[:n]
            self.pin_log()
            result = self.run_cli(1, check=True)
            self.assertEqual(result["history"]["assignments"]["weights"]["state"], state)
            self.assertIn(f"events[{n-1}]", result["errors"]["/history/weights"])
            self.assertEqual(result["claims"]["table"]["status"], "reopen")
            self.assertEqual(result["claims"]["abstract"]["by"], ["table"])
            self.assertEqual(result["claims"]["lemma"]["status"], "current")

    def test_one_reader_cannot_clear_anothers_dispute(self):
        response, final = deepcopy(self.events[2:])
        self.events[-1]["verdict"] = "dispute"
        self.events.extend([dict(self.events[0], id="replication", reviewer="replicator", revision=self.pin),
                            dict(self.events[1], id="replication", reviewer="replicator",
                                 verdict="clear", severity="none", reason="Recovered the equal-task result.")])
        self.assertEqual(self.run_cli(1)["history"]["assignments"]["weights"]["state"], "dispute")
        self.events.extend([response, final])
        self.pin_log()
        self.assertEqual(self.run_cli(check=True)["status"], "current")

    def test_revision_change_reopens_assignment_until_new_report(self):
        self.study["claims"]["table"]["text"] = "This holds for every possible weighting."
        stale = self.run_cli(1)
        self.assertIn("stale assignment", stale["errors"]["/history/weights"])
        self.assertEqual(stale["claims"]["abstract"]["status"], "blocked")
        self.assertEqual(stale["claims"]["lemma"]["status"], "unreviewed")
        revision = stale["claims"]["table"]["sha256"]
        self.events.append(dict(id="weights", action="reopen", revision=revision, reason="New universal wording"))
        self.events.append(dict(self.events[1], verdict="object"))
        self.assertIn("answer the objection", self.run_cli(1, previous=True)["errors"]["/history/weights"])

    def test_withdrawal_requires_removing_live_uses(self):
        self.events[-2]["target"] = "withdrawn"
        self.events[-1].update(target="withdrawn", verdict="withdraw", reason="Counterexample stands.")
        result = self.run_cli(1)
        self.assertEqual(result["history"]["withdrawn"], ["table"])
        self.assertEqual(result["claims"]["abstract"]["by"], ["table"])
        del self.study["claims"]["table"]
        self.assertIn("missing IDs", self.run_cli(2))
        del self.study["claims"]["abstract"]
        del self.study["comparisons"]["tasks"]
        self.review["claims"] = {"lemma": self.review["claims"]["lemma"]}
        self.review["differences"] = {}
        self.pin_log()
        self.assertEqual(self.run_cli(check=True)["status"], "current")

    def test_withdrawn_claim_cannot_return_as_supporting_artifact(self):
        self.events.append(dict(id="weights", action="reopen", revision=self.pin, reason="Contradiction"))
        self.events.extend([dict(self.events[1]), dict(self.events[2], target="withdrawn"),
                            dict(self.events[3], target="withdrawn", verdict="withdraw")])
        del self.study["claims"]["table"]
        del self.study["comparisons"]["tasks"]
        self.study["artifacts"]["table"] = "attempts.json"
        result = self.run_cli(1, previous=True)
        self.assertEqual(result["claims"]["abstract"]["by"], ["table"])
        self.assertIn("withdrawn ID", result["errors"]["/history/weights"])

    def test_withdrawal_must_address_the_exact_prior_statement(self):
        victim = self.review["claims"].pop("abstract")
        del self.study["claims"]["abstract"]
        cycle = [dict(event, id="retire") for event in self.events]
        cycle[0].update(claim="abstract", revision=self.review["claims"]["lemma"])
        cycle[2].update(target="withdrawn")
        cycle[3].update(target="withdrawn", verdict="withdraw")
        self.events.extend(cycle)
        self.pin_log()
        held = self.run_cli(1, check=True, previous=True)
        self.assertIn("exact previously reviewed", held["errors"]["/history/retire"])
        cycle[0]["revision"] = victim
        self.pin_log()
        accepted = self.run_cli(check=True, previous=True)
        self.assertEqual(accepted["history"]["withdrawn"], ["abstract"])
        self.assertEqual(accepted["history"]["assignments"]["retire"]["revision"], victim)

    def test_voluntary_withdrawal_needs_each_reviewers_decision(self):
        victim = self.review["claims"].pop("abstract")
        del self.study["claims"]["abstract"]
        for reader in ("r1", "r2"):
            self.events.extend([dict(self.events[0], id=reader, reviewer=reader, claim="abstract", revision=victim),
                                dict(self.events[1], id=reader, reviewer=reader, verdict="clear", severity="none")])
        for reader in ("r1", "r2"):
            self.events.append(dict(self.events[2], id=reader, target="withdrawn", answer="Retire this headline"))
            self.events.append(dict(self.events[3], id=reader, reviewer=reader, target="withdrawn", verdict="withdraw"))
        last = self.events.pop()
        self.pin_log()
        self.assertIn("/history/r2", self.run_cli(1, check=True, previous=True)["errors"])
        self.events.append(last)
        self.pin_log()
        self.assertEqual(self.run_cli(check=True, previous=True)["status"], "current")

    def test_protected_prefix_catches_resealed_edit_and_silent_removal(self):
        self.events[1]["access"] = "Changed exposure account"
        self.pin_log()
        self.assertIn("prefix", self.run_cli(2, check=True, previous=True))
        self.events[1]["access"] = self.read("history.json")["events"][1]["access"]
        self.pin_log()
        del self.study["claims"]["abstract"]
        del self.review["claims"]["abstract"]
        self.assertIn("abstract", self.run_cli(1, check=True, previous=True)["errors"]["/previous"])
        self.events.pop()
        self.assertIn("prefix", self.run_cli(2, previous=True))

    def test_response_bytes_and_pinned_access_are_checked(self):
        self.events[1]["access"] = "Saw final scores before choosing questions"
        self.assertIn("differs from review", self.run_cli(2, check=True))
        path = self.root / "attempts.json"
        path.write_text(path.read_text() + "\n")
        error = self.run_cli(2)
        self.assertIn("events[2]", error)
        self.assertIn("Restore the reviewed bytes", error)

    def test_wrong_actor_target_and_out_of_order_verdict(self):
        original = deepcopy(self.events)
        for i, updates in [(0, dict(owner="reader")), (1, dict(reviewer="author")),
                           (2, dict(owner="reader")), (2, dict(file="../outside")),
                           (3, dict(target="withdrawn")), (1, dict(severity="none")),
                           (1, dict(access=" ")), (1, dict(action="vote"))]:
            with self.subTest(i=i, updates=updates):
                self.events[:] = deepcopy(original)
                self.events[i].update(updates)
                self.assertIn(f"events[{i}]", self.run_cli(2))
        self.events[:] = original[:2] + original[3:]
        self.assertIn("response", self.run_cli(2))
        self.events[:] = [original[0], original[0]]
        self.assertIn("reused", self.run_cli(2))

    def test_narrowing_needs_a_new_target_and_continuity_accepts_append(self):
        self.events[0]["revision"] = self.pin
        self.assertIn("changed claim", self.run_cli(2))
        self.events[0]["revision"] = self.read("history.json")["events"][0]["revision"]
        self.events.append(dict(id="weights", action="reopen", revision=self.pin, reason="Follow-up"))
        self.events.append(dict(self.events[1], verdict="clear", severity="none", reason="Checked again"))
        self.pin_log()
        self.assertEqual(self.run_cli(check=True, previous=True)["status"], "current")

    def test_decimal_study_accepts_history_and_preserves_missed_criterion(self):
        self.study = self.read("transfer.json")
        self.events[:] = [dict(self.events[0], revision="a2262f92e536ef42f688d5c499e4b49c1e50f062308891b7efa43e2fce231635"),
                          dict(self.events[1], verdict="clear", severity="none",
                               reason="Loss improved on average and worsened in B.")]
        result = self.run_cli()
        self.assertEqual(result["comparisons"]["loss"]["criterion"], "missed")
        self.assertEqual(result["status"], "unreviewed")


if __name__ == "__main__":
    unittest.main()
