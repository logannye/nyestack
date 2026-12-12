"""Exercise combined effects, peak reservations and useful throughput at their boundaries."""

from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import unittest


HERE = Path(__file__).resolve().parent
GATE = run_path(str(HERE.parent / "skills/engineering-mode/scripts/verification_gate.py"))
COMPOSITION = GATE["composition"]()
SOURCE = {"reads": ["scores", "ids"], "writes": ["ranking"], "transfers": ["prefix"],
          "emits": [], "capabilities": ["publish"]}
READER = {"reads": ["ranking"], "writes": [], "transfers": [], "emits": ["winner"], "capabilities": []}
ORDER = {"provider": "cache", "consumer": "worker", "property": "order", "value": "exact"}
EFFECTS = {"kind": "effects", "actors": {"cache": SOURCE, "worker": READER}, "links": [ORDER]}
RESOURCES = {"kind": "resources", "limits": {"bytes": 10, "handles": 1},
             "required": {"old": "bytes", "new": "bytes", "file": "handles"}}
RATE = {"kind": "throughput", "workload_sha256": "d" * 64, "min_per_second": 90,
        "baseline_per_second": 100, "max_regression_bps": 500, "offered": 100, "max_failed": 5}
COUNTS = {"workload_sha256": "d" * 64, "correct": 95, "failed": 2, "timed_out": 2,
          "rejected": 1, "elapsed_ns": 1_000_000_000}


def effects(order):
    return {"actors": {"cache": {**SOURCE, "provides": {"order": order}, "needs": {}},
                       "worker": {**READER, "provides": {}, "needs": {"order": "exact"}}}}


def check(rule, facts):
    COMPOSITION["validate_rule"](rule, "fixture", GATE)
    return COMPOSITION["check_facts"](GATE, {"rule": rule}, facts, {}, {})


class SystemsTests(unittest.TestCase):
    def test_combined_producer_change_reopens_unchanged_consumer(self):
        """The unchanged reader relies on exact ordering when trimming a cached ranking."""
        fixture = run_path(str(HERE / "test_composition.py"))["CompositionTests"]()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        checks = fixture.data["contracts"]["worker"]["stages"]["merge"]["checks"]
        checks["joint"]["rule"] = EFFECTS
        (fixture.repo / "src/worker").write_text("first ranked member wins")
        fixture.combine()
        for order, exit_code in (("bucket", 1), ("exact", 0)):
            with self.subTest(order=order):
                (fixture.repo / "src/cache").write_text(order)
                fixture.make_candidate()
                fixture.plan = fixture.cli("plan")
                self.assertIn("worker", fixture.plan["composition"]["invalidated"])
                self.assertEqual(fixture.git("diff", "--name-only", fixture.base, fixture.candidate, "--", "src"),
                                 "src/cache")
                observed = fixture.git("show", fixture.candidate + ":src/cache")
                for row in fixture.plan["obligations"]:
                    fixture.issue(row["guarantee"])
                fixture.issue("worker", kind="effects", facts=effects(observed))
                result = fixture.verify(code=exit_code)
                if exit_code:
                    self.assertEqual(len(result["problems"]), 1)
                    self.assertIn("cache -> worker (order)", result["problems"][0])
                else:
                    self.assertEqual(result["observations"]["worker/joint"], {"actors": 2, "links": 1})

    def test_changes_of_effects_and_hidden_needs(self):
        observed = effects("exact")
        observed["actors"]["cache"]["reads"] = ["ids", "scores"]
        self.assertEqual(check(EFFECTS, observed)["links"], 1)
        for field, value in (("needs", {"units": "bytes"}), ("reads", ["ids"]),
                             ("capabilities", ["publish", "delete"]), ("emits", ["debug"]),
                             ("writes", []), ("transfers", ["all"]), ("provides", False)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                changed = deepcopy(observed)
                changed["actors"]["cache"][field] = value
                check(EFFECTS, changed)

    def test_link_policy_rejects_duplicate_self_and_unknown_actor(self):
        for links in ([ORDER, ORDER], [{**ORDER, "consumer": "cache"}], [{**ORDER, "provider": "other"}]):
            with self.subTest(links=links), self.assertRaises(ValueError):
                COMPOSITION["validate_rule"]({**EFFECTS, "links": links}, "fixture", GATE)

    def test_reservations_count_live_overlap_across_generations(self):
        def event(name, amount):
            return [{"op": op, "id": name, "amount": amount} for op in ("acquire", "release")]

        old, new, file = event("old", 6), event("new", 4), event("file", 1)
        history = [old[0], file[0], new[0], old[1], file[1], new[1]]
        self.assertEqual(check(RESOURCES, {"events": history}), {"peaks": {"bytes": 10, "handles": 1}, "closed": 3})
        larger = event("new", 5)
        self.assertEqual(check(RESOURCES, {"events": old + larger + file})["peaks"]["bytes"], 6)
        with self.assertRaisesRegex(ValueError, "bytes reached 11"):
            check(RESOURCES, {"events": [old[0], *larger, old[1], *file]})
        for bad in (history[:-1], history + [new[1]], old + new, old + new + event("file", True),
                    old + file + [new[0], larger[1]], old + new + file + old, file[::-1] + new + old):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check(RESOURCES, {"events": bad})
        with self.assertRaises(ValueError):
            check({**RESOURCES, "limits": {"bytes": 10}}, {"events": history})

    def test_throughput_checks_exact_bound_and_every_offered_operation(self):
        self.assertEqual(check(RATE, COUNTS), {"correct": 95, "lost": 5, "per_second_floor": 95})
        # At 95 correct/s the regression limit binds. Independently make the absolute floor bind.
        for rule in (RATE, {**RATE, "min_per_second": 95, "max_regression_bps": 1000}):
            with self.subTest(rule=rule), self.assertRaisesRegex(ValueError, "throughput"):
                check(rule, {**COUNTS, "elapsed_ns": 1_000_000_001})
        for change in ({"correct": 94, "rejected": 2, "elapsed_ns": 1}, {"failed": 1},
                       {"elapsed_ns": 0}, {"rejected": True}, {"workload_sha256": "e" * 64}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(RATE, {**COUNTS, **change})
        for change in ({"max_regression_bps": 10001}, {"max_failed": 100}, {"offered": 100.0}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                check({**RATE, **change}, COUNTS)


class DiscoveryTests(unittest.TestCase):
    def test_discovered_input_can_reopen_an_unchanged_consumer(self):
        fixture = run_path(str(HERE / "test_composition.py"))["CompositionTests"]()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.data["dependency_stages"] = ["merge"]
        fixture.combine("src/generated")
        self.assertIn("context.dependencies", fixture.cli("plan", code=2))
        inputs = {k: ["src/" + k] for k in fixture.data["contracts"]}
        inputs["cache"].append("src/generated")
        inventory = dict(base=fixture.base, candidate=fixture.candidate, inputs=inputs)

        def plan(code):
            fixture.context.write_text(json.dumps({**fixture.config, "dependencies": inventory}))
            return fixture.cli("plan", code=code)

        composition = plan(0)["composition"]
        self.assertEqual(composition["invalidated"], ["api", "boot", "cache", "worker"])
        self.assertEqual(composition["premises"], ["store"])
        inventory["candidate"] = fixture.head
        self.assertIn("inventory", plan(2))
        inventory["candidate"] = fixture.candidate
        inputs.pop("store")
        self.assertIn("inputs", plan(2))

    def test_unrelated_effect_claim_is_not_an_ordering_guarantee(self):
        # Both values remain on the correct side of the threshold and inside tolerance.
        numeric = {"kind": "specialist", "skill": "verify-numerics", "policy": {
            "reference": [201, 202], "max_error": 1, "threshold": 190, "unit": "points"}}
        check(numeric, {"values": [202, 201], "unit": "points", "decisions": [True, True]})
        rank = {"kind": "specialist", "skill": "design-algorithms", "policy": {
            "scores": [201, 202], "shards": [[0, 1]], "k": 1, "tie": "id-asc"}}
        with self.assertRaisesRegex(ValueError, "omitted better"):
            check(rank, {"sent": [[0]], "result": [0]})
        check(rank, {"sent": [[1]], "result": [1]})

    def test_control_outcomes_require_sensitivity_and_specificity(self):
        policy = {"kind": "controls", "mutations": {"round": "threshold"}, "alternatives": ["rename"],
                  "oracle_sha256": "a" * 64, "min_cases": 20}
        facts = {"seed": 0, "cases": 20, "oracle_sha256": "a" * 64, "baseline": "pass", "restored": "pass",
                 "mutations": {"round": {"status": "detected", "assertion": "threshold", "replay_sha256": "b"*64}},
                 "alternatives": {"rename": "pass"}}
        self.assertEqual(check(policy, facts)["detected"], 1)
        for key, value in (("cases", 19), ("restored", "unknown"), ("baseline", "failed"),
                           ("alternatives", {"rename": "fail"}), ("mutations", {}), ("seed", False)):
            with self.assertRaises(ValueError):
                check(policy, {**facts, key: value})
        for key, value in (("status", "compiler error"), ("assertion", "unrelated")):
            bad = deepcopy(facts)
            bad["mutations"]["round"][key] = value
            with self.assertRaises(ValueError):
                check(policy, bad)
