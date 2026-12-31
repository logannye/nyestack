"""Synthetic disclosed protocol tests. No scientific or holdout observations."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

import discovery_study as study  # noqa: E402
from engine_io import key  # noqa: E402


def panel(n=1):
    plan = study.example()["plan"]
    first = plan["units"][0]
    for i in range(1, n):
        unit = deepcopy(first)
        for name in ("family", "dependency", "template", "author"):
            unit[name] = key([i, name])
        for j, task in enumerate(unit["tasks"]):
            task["question"] += " " + str(i)
            task["target"] = key([i, j, "target"])
            task["reference"] = key([i, j, "reference"])
            task["controls"] = [key([i, j, c]) for c in task["controls"]]
        plan["units"].append(unit)
    return plan


def proof(i):
    return key(["proof", i])


def clue(i):
    return key(["clue", i])


class Fixture:
    """A solver that can chain two prior products, plus an independent outcome table."""

    def __init__(self, plan, routes=None):
        self.plan = plan
        self.routes = routes or ["chain"] * len(plan["units"])
        self.questions = {t["question"]: j for u in plan["units"] for j, t in enumerate(u["tasks"])}
        self.goals = {t["target"]: (i, j) for i, u in enumerate(plan["units"])
                      for j, t in enumerate(u["tasks"])}
        self.views = []
        self.first = None

    def solve(self, view):
        self.views.append(deepcopy(view))
        j = self.questions[view["question"]]
        return dict(answer=proof(j), parents=[x for x in view["memory"] if x == proof(j-1)])

    def read(self, ticket, view, submission):
        i, j = self.goals[ticket["target"]]
        route = self.routes[i]
        receipt = key(["observer", ticket])
        if not j:
            self.first = receipt
        parents = [] if j == 0 else [proof(j-1)]
        hints, withdrawn, regenerated = [], [], []
        if route == "direct" or (route == "retrieve" and view["catalog"]):
            parents = []
        if route == "one" and j == 2:
            parents = [proof(0)]
        if route == "hint" and j == 1:
            parents, hints = [], [clue(0)]
        if route == "correct" and j == 1 and view["memory"]:
            withdrawn = [self.first]
        if route == "terminal-correction" and j == 2:
            withdrawn = [receipt]
        if route == "rediscover" and j == 2 and proof(1) not in view["memory"] and clue(1) not in view["memory"]:
            if len(view["memory"]) == 4 and proof(0) not in view["memory"]:
                regenerated = [proof(1)]
        valid = (route != "none" and submission["answer"] == proof(j)
                 and set(parents + hints) <= set(view["memory"] + regenerated))
        status = ("refuted" if route == "refute" and j == 2 else "accepted") if valid else "failed"
        return study.observation(ticket, view, submission, status=status, costs=dict.fromkeys(study.COSTS, 1),
                                 receipt=receipt, products=[proof(j), clue(j)] if valid else [],
                                 used=parents if valid else [], hints=hints if valid else [],
                                 withdrawn=withdrawn if valid else [], regenerated=regenerated,
                                 failures=[] if valid else [key(["failed", submission])])

    def execute(self, **kwargs):
        return study.execute(self.plan, self.solve, self.read, expected=key(self.plan), **kwargs)


class DiscoveryStudy(unittest.TestCase):
    def setUp(self):
        self.plan = panel()
        self.tasks = self.plan["units"][0]["tasks"]

    def test_protocol_digests_cannot_become_products_or_receipts(self):
        task = self.tasks[-1]
        for handle in [key(self.plan), key(task), key(task["question"]), task["reference"], task["target"]]:
            for field in ["products", "receipt", "failures"]:
                with self.subTest(field=field, digest=handle), self.assertRaises(ValueError):
                    f = Fixture(self.plan)
                    read = f.read

                    def alter(ticket, view, submission):
                        row = read(ticket, view, submission)
                        row[field] = handle if field == "receipt" else [handle]
                        return row

                    f.read = alter
                    f.execute()

    def test_freeze_and_blind_dispatch(self):
        fingerprint = study.run(study.example())
        self.assertEqual(fingerprint["plan"], key(self.plan))
        self.assertFalse(fingerprint["grants_reuse"])
        f = Fixture(self.plan)
        out = f.execute()
        self.assertEqual(len(f.views), 18)
        self.assertEqual(len(out["transcript"]["events"]), len(f.views))
        for v, e in zip(f.views, out["exposures"], strict=True):
            self.assertEqual(set(v), {"question", "catalog", "memory", "seed", "budget"})
            self.assertEqual(v["question"], self.tasks[e["stage"]]["question"])
            self.assertEqual(v["seed"], self.plan["seed"])
            self.assertEqual(v["budget"], self.plan["budget"] - len(study.COSTS) * e["stage"])
            self.assertEqual(v["catalog"], [] if e["arm"] == "direct" else self.plan["catalog"])
            self.assertEqual(key(v), e["view"])
            if e["arm"] in ("direct", "static") or (e["arm"] == "one-generation" and e["stage"] < 2):
                self.assertEqual(v["memory"], [])
        self.assertNotIn(self.tasks[2]["reference"], str(out))
        self.assertNotIn(self.tasks[2]["target"], str(out))
        self.assertFalse(out["grants_reuse"])
        self.assertIsNone(out["prospective_score"])

    def test_transitive_withdrawals_charge_same_prefix(self):
        out = Fixture(self.plan).execute()
        self.assertEqual(out["primary"]["accepted"], dict(direct=0, static=0, growing=1, **{"one-generation": 0}))
        self.assertEqual(out["primary"]["dependent_wins"], 1)
        unit = out["units"][0]
        self.assertTrue(unit["dependent_win"])
        self.assertEqual(unit["arms"]["growing"]["parents"], [0, 1])
        self.assertEqual(unit["arms"]["growing"]["fields_on_path"], 3)
        self.assertEqual(len(unit["cuts"]), 2)
        for j, cut in enumerate(unit["cuts"]):
            held, drop, sham = (cut["branches"][b] for b in ("hold", "drop", "control"))
            removed = {token(k) for k in range(j, 2) for token in (proof, clue)}
            matched = {x for t in self.tasks[j:2] for x in t["controls"][:2]}
            self.assertEqual(set(drop["removed"]), removed)
            self.assertEqual(set(sham["removed"]), matched)
            self.assertEqual(held["removed"], [])
            self.assertEqual(held["paid"], drop["paid"])
            self.assertEqual(held["paid"], sham["paid"])
            self.assertEqual(cut["sunk"], 2 * len(study.COSTS))
            self.assertTrue(cut["loss"])
            self.assertFalse(drop["accepted"])
            self.assertTrue(held["accepted"] and sham["accepted"])
            for e in out["exposures"]:
                if e["donor"] == j:
                    self.assertEqual(cut["checkpoint"], e["checkpoint"])
                    self.assertTrue(set(e["memory"]).isdisjoint(cut["branches"][e["branch"]]["removed"]))

    def test_strong_controls_and_hint_only_use(self):
        for route, expected in (("direct", [1, 1, 1, 1]), ("retrieve", [0, 1, 1, 1]),
                                ("one", [0, 0, 1, 1]), ("none", [0] * 4), ("hint", [0, 0, 0, 1])):
            with self.subTest(route=route):
                out = Fixture(self.plan, [route]).execute()
                self.assertEqual(list(out["primary"]["accepted"].values()), expected)
                self.assertFalse(out["units"][0]["dependent_win"])
                self.assertEqual(out["units"][0]["cuts"], [])
                self.assertEqual(out["primary"]["delta"], int(route == "hint"))

    def test_rediscovery_retains_cost_and_prevents_credit(self):
        unit = Fixture(self.plan, ["rediscover"]).execute()["units"][0]
        drop = unit["cuts"][0]["branches"]["drop"]
        self.assertTrue(drop["accepted"])
        self.assertEqual(drop["regenerated"], [proof(1)])
        self.assertGreater(drop["costs"]["recovery"], 0)
        self.assertFalse(unit["dependent_win"])

    def test_corrections_reopen_descendants_and_preserve_charges(self):
        for route, live in (("correct", []), ("terminal-correction", [0, 1])):
            with self.subTest(route=route):
                out = Fixture(self.plan, [route]).execute()
                row = out["units"][0]["arms"]["growing"]
                self.assertFalse(row["accepted"])
                self.assertEqual(row["live"], live)
                self.assertEqual(row["corrections"], 1)
                self.assertEqual(row["paid"], 3 * len(study.COSTS))
                if not live:
                    last = next(e for e in out["exposures"] if e["arm"] == "growing" and e["stage"] == 2)
                    self.assertFalse(last["memory"])

    def test_units_are_paired_once_even_with_multiple_replays(self):
        out = Fixture(panel(4), ["none", "refute", "one", "direct"]).execute()
        primary = out["primary"]
        self.assertEqual(primary["units"], 4)
        self.assertEqual(primary["accepted"], {"direct": 1, "static": 1, "one-generation": 2, "growing": 3})
        self.assertEqual(primary["strongest"], ["one-generation"])
        self.assertEqual(primary["comparisons"]["direct"]["paired"], [0, 1, 1, 0])
        self.assertEqual(primary["comparisons"]["direct"]["interval_ppm"], [-1000000, 1000000])
        self.assertEqual(primary["comparisons"]["one-generation"]["ties"], 3)
        self.assertEqual(primary["delta"], 1)
        self.assertEqual(out["units"][1]["arms"]["growing"]["statuses"][-1], "refuted")

    def test_budget_exhaustion_preserves_families_and_failed_attempts(self):
        for over in (0, 1):
            self.plan["budget"] = 2 * len(study.COSTS) - over
            out = Fixture(self.plan, ["none"]).execute()
            arm = out["units"][0]["arms"]["static"]
            self.assertEqual(arm["paid"], 2 * len(study.COSTS))
            self.assertEqual(len(out["exposures"]), 8)
            self.assertEqual(arm["unattempted"], 1)
            self.assertEqual(arm["costs"]["failures"], 2)
            self.assertEqual(out["primary"]["all_within_budget"], not over)
            self.assertEqual(out["primary"]["comparisons"]["direct"]["ties"], 1)
            self.assertEqual(out["primary"]["accepted"]["growing"], 0)

    def test_plan_refuses_overlap_leaks_and_type_drift_before_dispatch(self):
        for field, value in (("budget", True), ("seed", -1), ("exposure", "public"), ("schema", 1),
                             ("proof", True), ("units", []), ("catalog", [])):
            with self.subTest(field=field):
                plan = dict(self.plan, **{field: value})
                with self.assertRaisesRegex(ValueError, "NYE-STUDY-02"):
                    study.run(dict(op="plan", plan=plan))
        for field in ("family", "template", "dependency", "author"):
            plan = panel(2)
            plan["units"][1][field] = plan["units"][0][field]
            with self.assertRaisesRegex(ValueError, "duplicate"):
                Fixture(plan).execute()
        for field, value in (("target", self.tasks[1]["target"]), ("question", self.tasks[1]["question"]),
                             ("question", "Answer " + self.tasks[1]["reference"]), ("reference", False),
                             ("controls", None), ("field", self.tasks[1]["field"])):
            plan = panel()
            plan["units"][0]["tasks"][0][field] = value
            with self.assertRaisesRegex(ValueError, "NYE-STUDY-02"):
                study.run(dict(op="plan", plan=plan))

    def test_untrusted_audit_never_scores(self):
        out = Fixture(self.plan).execute()
        replay = study.run(dict(op="assess", plan=self.plan, transcript=out["transcript"]))
        self.assertEqual(replay["primary"], out["primary"])
        self.assertEqual(replay["basis"], "untrusted-projection")
        self.assertIsNone(replay["prospective_score"])
        for change in (lambda rows: rows.pop(), lambda rows: rows.append(rows[0]),
                       lambda rows: rows.reverse(), lambda rows: rows[0].update(receipt=rows[1]["receipt"]),
                       lambda rows: rows[0].update(used=[proof(1)]), lambda rows: rows[0].update(hints=[clue(1)]),
                       lambda rows: rows[0].update(status="proven"), lambda rows: rows[0].update(regenerated=[proof(1)]),
                       lambda rows: rows[0].update(withdrawn=[key("stale")]),
                       lambda rows: rows[0]["costs"].update(search=True),
                       lambda rows: rows[0]["costs"].update(readback=0),
                       lambda rows: rows[0]["costs"].pop("failures")):
            transcript = deepcopy(out["transcript"])
            change(transcript["events"])
            with self.assertRaisesRegex(ValueError, "NYE-STUDY-02"):
                study.run(dict(op="assess", plan=self.plan, transcript=transcript))

    def test_reject_stale_and_self_certified_observations(self):
        f = Fixture(self.plan)
        with self.assertRaisesRegex(ValueError, "expected"):
            study.execute(self.plan, f.solve, f.read, expected=key("prior"))
        with self.assertRaisesRegex(ValueError, "independent"):
            study.execute(self.plan, f.solve, None, expected=key(self.plan))
        with self.assertRaisesRegex(ValueError, "submission"):
            study.execute(self.plan, f.solve, lambda t, v, s: dict(submission=key(t)), expected=key(self.plan))
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            study.run(dict(op="assess", plan=self.plan, transcript=dict(events=[], trusted=True)))

    def test_prospective_release_is_separate_from_solver_and_transcript(self):
        # Synthetic fixture exercises the custody interface, without a fresh study.
        self.plan["exposure"] = "prospective"
        f = Fixture(self.plan)
        with self.assertRaisesRegex(ValueError, "authorize"):
            f.execute()
        grant = dict(plan=key(self.plan), custodian=self.plan["pins"]["custodian"],
                     reader=self.plan["pins"]["reader"], receipt=key("disclosed fixture"))
        with self.assertRaisesRegex(ValueError, "authorize"):
            f.execute(authorize=lambda _: dict(grant, plan=key("stale")))
        self.assertEqual(f.views, [])
        out = f.execute(authorize=lambda _: grant)
        self.assertEqual(out["prospective_score"], 1)
        log = study.run(dict(op="assess", plan=self.plan, transcript=out["transcript"]))
        self.assertIsNone(log["prospective_score"])
        self.assertIsNone(log["custody"])

    def test_better_direct_solver_and_separate_receiving_use(self):
        plan = panel(12)
        fixture = Fixture(plan, ["direct"] * 12)

        def read(ticket, view, submission):
            row = fixture.read(ticket, view, submission)
            if not view["catalog"]:
                row["receiving_use"] = key(["project", ticket])
            elif fixture.questions[view["question"]] == 2:
                row.update(status="timeout", products=[], failures=[key(submission)])
            return row

        out = study.execute(plan, fixture.solve, read, expected=key(plan))
        self.assertEqual(out["primary"]["strongest"], ["direct"])
        self.assertEqual(out["primary"]["delta"], -12)
        self.assertLess(out["primary"]["comparisons"]["direct"]["interval_ppm"][1], 0)
        self.assertEqual(out["units"][0]["arms"]["direct"]["receiving_uses"], [0, 1, 2])
        self.assertEqual(out["units"][0]["arms"]["static"]["receiving_uses"], [])
        self.assertIsNone(out["empirical_adequacy"])

    def test_control_used_as_hint_cannot_be_irrelevant(self):
        f = Fixture(self.plan)
        control = self.tasks[0]["controls"][0]

        def read(ticket, view, submission):
            row = f.read(ticket, view, submission)
            if f.questions[view["question"]] == 1 and control in view["memory"]:
                row["hints"] = [control]
            return row

        unit = study.execute(self.plan, f.solve, read, expected=key(self.plan))["units"][0]
        self.assertFalse(unit["cuts"][0]["matched"])
        self.assertFalse(unit["dependent_win"])

    def test_terminal_or_replayed_clue_invalidates_irrelevant_withdrawal(self):
        control = self.tasks[0]["controls"][0]
        for phase in ("main", "hold", "drop", "later-control"):
            f = Fixture(self.plan)
            calls = []

            def read(ticket, view, submission):
                row = f.read(ticket, view, submission)
                memory = view["memory"]
                if f.questions[view["question"]] == 2 and control in memory:
                    if len(memory) == 8:
                        calls.append("main" if not calls else "hold")
                    elif proof(1) in memory:
                        calls.append("later-control")
                    else:
                        calls.append("drop")
                    if calls[-1] == phase:
                        row["hints"] = [control]
                return row

            with self.subTest(phase=phase):
                out = study.execute(self.plan, f.solve, read, expected=key(self.plan))
                self.assertIn(phase, calls)
                replay = study.run(dict(op="assess", plan=self.plan, transcript=out["transcript"]))
                for result in (out, replay):
                    unit = result["units"][0]
                    cut = unit["cuts"][0]
                    self.assertFalse(cut["matched"])
                    self.assertEqual(cut["control_conflicts"], [control])
                    self.assertFalse(cut["loss"])
                    self.assertFalse(unit["dependent_win"])
                    self.assertEqual(result["primary"]["dependent_wins"], 0)

    def test_receiving_decision_must_be_distinct_from_the_entire_study(self):
        for mode in ("reference", "control", "field", "catalog", "plan", "proof", "prior-proof",
                     "future-proof", "prior-receipt", "future-receipt", "repeat", "ticket", "submission"):
            f = Fixture(self.plan)
            decision = key("project-decision")
            calls = []

            def read(ticket, view, submission):
                row = f.read(ticket, view, submission)
                if mode == "future-receipt" and len(calls) == 1:
                    row["receipt"] = decision
                if row["status"] in study.CLOSED:
                    aliases = dict(reference=ticket["reference"], control=self.tasks[0]["controls"][0],
                                   field=self.tasks[0]["field"], catalog=self.plan["catalog"][0],
                                   plan=key(self.plan), proof=row["products"][0], ticket=row["ticket"],
                                   submission=row["submission"])
                    if mode in aliases:
                        row["receiving_use"] = aliases[mode]
                    if mode == "future-proof" and not calls:
                        row["receiving_use"] = proof(1)
                    if mode == "repeat" or (mode == "future-receipt" and not calls):
                        row["receiving_use"] = decision
                    if mode.startswith("prior-") and len(calls) >= 3:
                        row["receiving_use"] = (calls[0]["receipt"] if mode == "prior-receipt"
                                                else calls[0]["products"][0])
                calls.append(row)
                return row

            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "receiving_use"):
                study.execute(self.plan, f.solve, read, expected=key(self.plan))

    def test_clues_cannot_prove_and_failure_cannot_grant_use(self):
        f = Fixture(self.plan)
        for change, field in ((dict(used=[clue(0)]), "used"),
                              (dict(status="failed", products=[], receiving_use=key("uptake")), "receiving_use")):
            def read(ticket, view, submission):
                row = f.read(ticket, view, submission)
                if clue(0) in view["memory"]:
                    row.update(change)
                return row

            with self.assertRaisesRegex(ValueError, field):
                study.execute(self.plan, f.solve, read, expected=key(self.plan))


if __name__ == "__main__":
    unittest.main()
