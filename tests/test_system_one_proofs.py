"""Exercise the assignment recipient, including contested writes and a broken implementation."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
from threading import Barrier
import unittest


CHECKER = runpy.run_path(str(Path(__file__).with_name("check_system_one_proofs.py")))
POLICY = runpy.run_path(str(CHECKER["POLICY"]))
Ticket = POLICY["Ticket"]
BOUNDARY = POLICY["Reading"]("ticket", 1, 0, 0, 1000, 9000)


class AssignmentTests(unittest.TestCase):
    def setUp(self):
        self.ticket = Ticket("ticket", authorized=True)

    def test_failures_leave_the_assignment_available(self):
        for field, cases in {
            "risk": [False, None, -1, 1001, float("nan"), "0"],
            "fit": [None, 8999, 10001, 9100.0, float("inf")],
            "winner": [False, -1, 1, 2],
            "fit_for": [0.0, 1, None],
        }.items():
            for value in cases:
                with self.subTest(field=field, value=value):
                    self.assertEqual(self.ticket.commit(replace(BOUNDARY, **{field: value})), "review")
                    self.assertEqual(self.ticket.assignments(), ())
        self.assertEqual(self.ticket.commit(BOUNDARY), "assigned")
        self.assertEqual(self.ticket.assignments(), (BOUNDARY,))

    def test_scope_revision_and_revocation(self):
        for scope, grant in [(" ", True), ("ticket", 1)]:
            with self.assertRaises(ValueError):
                Ticket(scope, authorized=grant)
        for scope in ("", "another", None):
            self.assertEqual(self.ticket.commit(replace(BOUNDARY, scope=scope)), "denied")
        for revision in (True, 2):
            self.assertEqual(self.ticket.commit(replace(BOUNDARY, revision=revision)), "stale")
        self.ticket.correct()
        self.assertEqual(self.ticket.commit(BOUNDARY), "stale")
        self.ticket.revoke()
        self.assertEqual(self.ticket.commit(replace(BOUNDARY, revision=2)), "denied")
        self.assertEqual(self.ticket.assignments(), ())

    def test_lost_acknowledgment_never_reapplies(self):
        self.ticket.commit(BOUNDARY)
        self.assertEqual(self.ticket.commit(replace(BOUNDARY)), "duplicate")
        for risk in (999, 1000.0):
            self.assertEqual(self.ticket.commit(replace(BOUNDARY, risk=risk)), "conflict")
        self.ticket.correct()
        self.assertEqual(self.ticket.commit(BOUNDARY), "stale")
        self.assertEqual(self.ticket.commit(replace(BOUNDARY, revision=2)), "conflict")
        self.ticket.revoke()
        self.assertEqual(self.ticket.commit(replace(BOUNDARY, revision=2)), "denied")
        self.assertEqual(self.ticket.assignments(), (BOUNDARY,))

    def test_concurrent_valid_winners_create_one_assignment(self):
        barrier = Barrier(2, timeout=5)
        candidates = (BOUNDARY, replace(BOUNDARY, winner=1, fit_for=1, risk=0, fit=10000))

        def deliver(reading):
            barrier.wait()
            return self.ticket.commit(reading)

        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(deliver, candidates))
        self.assertCountEqual(outcomes, ["assigned", "conflict"])
        self.assertEqual(self.ticket.assignments(), (candidates[outcomes.index("assigned")],))

    def test_replay_triage_contract_against_recipient(self):
        """Drive synthetic readings through the recipient. Count only effects of the new delivery."""
        examples = CHECKER["SKILL"] / "examples"
        contract = examples / "triage.json"
        records = {"contract_sha256": sha256(contract.read_bytes()).hexdigest(),
                   "subject": {"build": "example-v1", "model": "jev-synthetic-v1", "adapter": "normalized-v1",
                               "inputs": "triage-fixtures-v1", "policy": "triage-v1"},
                   "cases": []}
        scenarios = [
            ("success", BOUNDARY, "assigned"),
            ("without-authorized", BOUNDARY, "denied"),
            ("without-current", BOUNDARY, "stale"),
            ("without-complete", replace(BOUNDARY, risk=None), "review"),
            ("without-fit-for-winner", replace(BOUNDARY, fit_for=1), "review"),
            ("without-low-risk", replace(BOUNDARY, risk=1001), "review"),
            ("without-vacant", BOUNDARY, "duplicate"),
        ]
        for index, (key, reading, outcome) in enumerate(scenarios):
            row = {"id": key, "evidence": f"triage-negative-{index}" if index else "triage-positive"}
            recipient = Ticket("ticket", authorized=True)
            if key == "without-authorized":
                recipient.revoke()
            if key == "without-current":
                recipient.correct()
            if key == "without-vacant":
                self.assertEqual(recipient.commit(BOUNDARY), "assigned")
            prior = recipient.assignments()
            status = recipient.commit(reading)
            self.assertEqual(status, outcome)
            after = recipient.assignments()
            self.assertEqual(after[:len(prior)], prior)
            row["outcome"] = "use" if status == "assigned" else "hold"
            row["effects"] = ["assign-" + "AB"[item.winner] for item in after[len(prior):]]
            row["signals"] = None
            if status == "assigned":
                result = after[-1]
                row["signals"] = {"team": {"mass": {"A": 0.77, "B": 0.23}, "value": "AB"[result.winner]},
                                  "fit": result.fit / 10000, "risk": result.risk / 10000}
            records["cases"].append(row)
        self.assertEqual(records, json.loads((examples / "triage-observations.json").read_bytes()))
        check = runpy.run_path(str(CHECKER["SKILL"] / "scripts/check_contract.py"))["check"]
        with tempfile.TemporaryDirectory() as scratch:
            capture = Path(scratch) / "capture.json"
            capture.write_text(json.dumps(records))
            self.assertEqual(check(contract, capture)["hold"], 6)

    def test_adapter_replay_rejects_duplicate_writes(self):
        self.assertEqual(len(CHECKER["recipient_states"](POLICY)), 16)
        with tempfile.TemporaryDirectory() as scratch:
            mutant = Path(scratch) / "policy.py"
            mutant.write_text(CHECKER["POLICY"].read_text().replace("not self._assignments, reading", "True, reading"))
            with self.assertRaisesRegex(ValueError, "Ticket.commit"):
                CHECKER["recipient_states"](runpy.run_path(str(mutant)))


if __name__ == "__main__":
    unittest.main()
