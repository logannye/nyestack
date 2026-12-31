"""Check the calibration controller with synthetic observations. No Lean proof is asserted."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

import discovery_controls as controls
import discovery_search as search
from engine_io import key, sha


def synthetic(arm, outcome):
    """An independent interface fixture. The reader only checks joins and the branch schedule."""
    q = arm["request"]
    initial = [dict(target="p", shape="p", head=None, context=[])]

    def step(command):
        if outcome == "stopped":
            return dict(error="timeout", terminal=True, cost=command["limit"])
        if outcome == "miss":
            return dict(error="no progress", cost=command["limit"])
        n = command["parent"] + 1
        return dict(cost=1, id=n, goals=initial if n < len(q["resume"]) else [])

    trace = search.search(q, initial, step)
    receipt, source = None, None
    if trace["proof"]:
        proof = "set_option autoImplicit false\ntheorem nyAnswer " + q["target"] + " := by\n"
        proof += "".join("  " + line + "\n" for line in trace["proof"])
        use = "import NyProof\nset_option autoImplicit false\ntheorem nyReceived " + q["receiver"]["target"] + " :=\n  "
        use += q["receiver"]["term"] + "\n"
        import formal
        modules = {}
        for name, token, text, edges in [("NyProof", "nyAnswer", proof, []),
                                        ("NyUse", "nyReceived", use, ["nyAnswer"])]:
            export = dict(kind="theorem", shape=key(name), axioms=[])
            modules[name] = dict(kernel=name, source=sha(text.encode()), observation=key(name),
                                 imports=search.imports(text), exports={token: export},
                                 edges={token: edges}, values={token: edges.copy()})
        source = modules["NyProof"]["source"]
        lock = search.lean_environment
        spec = lock.POLICY["platforms"]["linux"]
        release = dict(lock=lock.LOCK_SHA256, platform="linux", toolchain=lock.POLICY["toolchain"],
                       commit=lock.COMMIT, **{k: spec[k] for k in ("runtime", "members", "tools")})
        pins = dict(release=release, observer=formal.disk_registry()[0]["observer"], optional=None)
        rejected = "import NyProof\nset_option autoImplicit false\ntheorem nyDenied "
        rejected += q["receiver"]["reject"] + " :=\n  " + q["receiver"]["term"] + "\n"
        receipt = dict(schema="nyestack.discovery.receipt/1", request=key(q), approval=arm["approval"],
                       pins=pins, proof=trace["proof"], modules=modules, dependencies=[],
                       refusal=dict(kind="type_mismatch", source=sha(rejected.encode()),
                                    diagnostic="NyReject.lean:4:2: error: Type mismatch\n"),
                       grants_reuse=False)
    return dict(case=arm["case"], arm=arm["arm"], request=key(q), trace=trace, receipt=receipt,
                source=source, trace_digest=key(trace), receipt_digest=key(receipt))


def comparison(outcome="found"):
    plan = controls.example()
    q = plan["cases"][0]["search"]
    q["budget"].update(total=100, per_step=100)
    layout = controls.run(plan)
    return dict(plan, op="compare", expected=layout["head"],
                observations=[synthetic(arm, outcome) for arm in layout["arms"]])


class ControlTests(unittest.TestCase):
    def test_preserves_original_and_separates_reference_inputs(self):
        data = controls.example()
        original = deepcopy(data)
        result = controls.run(data)
        self.assertEqual(data, original)
        self.assertFalse(result["grants_reuse"])
        self.assertFalse(result["sealed_trial"])
        arms = result["arms"]
        self.assertEqual([a["arm"] for a in arms],
                         "direct typed distractor reference instantiate witness residual".split())
        case = data["cases"][0]
        for i, arm in enumerate(arms):
            q = arm["request"]
            self.assertEqual({**q, "rules": case["search"]["rules"], "resume": []}, case["search"])
            self.assertEqual(arm["approval"], search.plan(q)["approval"])
            self.assertEqual(arm["reference_only"], i >= 3)
        self.assertEqual(arms[0]["request"]["rules"], [])
        self.assertEqual(arms[1]["request"], case["search"])
        self.assertEqual(arms[2]["request"]["rules"], case["distractors"])
        self.assertEqual(arms[3]["request"]["rules"], case["reference"])
        prefix = []
        for arm in arms[4:]:
            prefix += case[arm["arm"]]
            self.assertEqual(arm["request"]["resume"], prefix)
        arms[0]["request"]["budget"]["total"] = 1
        self.assertEqual(arms[1]["request"], original["cases"][0]["search"])
        self.assertEqual(data, original)

    def test_missing_and_invalid_controls(self):
        plan = controls.example()
        case = plan["cases"][0]
        case["distractors"] = []
        self.assertEqual(len(controls.run(plan)["arms"]), 6)
        for change in [dict(reference=[]), dict(distractors=["a"]), dict(residual=[]),
                       dict(distractors=["Nat.le_trans", "b"]), dict(distractors=["a", "a"]),
                       dict(witness=["sorry"]), dict(search=dict(case["search"], resume=["skip"])),
                       dict(search=dict(case["search"], requires=["Nat.le_trans"])),
                       dict(search=dict(case["search"], witnesses=["z"]))]:
            with self.assertRaises(ValueError):
                controls.run(dict(plan, cases=[dict(case, **change)]))
        with self.assertRaises(ValueError):
            controls.run(dict(plan, cases=[case, deepcopy(case)]))

    def test_no_execution_or_promotion_at_floor_or_ceiling(self):
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected process")):
            for outcome, flag in [("miss", "floor"), ("found", "ceiling"), ("stopped", "incomplete")]:
                request = comparison(outcome)
                result = controls.run(request)
                self.assertEqual(result["flags"]["typed"], flag)
                self.assertEqual(result["flags"]["direct"], flag)
                self.assertEqual(result["flags"]["residual"], flag)
                self.assertEqual(len(result["reports"]), len(request["observations"]))
                self.assertFalse(result["grants_reuse"])
                self.assertFalse(result["sealed_trial"])
                self.assertNotIn("score", result)
                if outcome != "found":
                    self.assertIsNotNone(result["reports"][0]["first_blocked"])

    def test_plan_drift_and_missing_or_swapped_attempts(self):
        baseline = comparison()
        for mutation in ("target", "imports", "budget", "head", "swap", "missing", "duplicate"):
            case = deepcopy(baseline)
            q, rows = case["cases"][0]["search"], case["observations"]
            if mutation == "target":
                q["target"] += " "
            if mutation == "imports":
                q["imports"] = ["Std"]
            if mutation == "budget":
                q["budget"]["attempts"] += 1
            if mutation == "head":
                case["expected"] = key("changed")
            if mutation == "swap":
                rows[0], rows[1] = rows[1], rows[0]
            if mutation == "missing":
                rows.pop()
            if mutation == "duplicate":
                rows[1] = rows[0]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                controls.run(case)

    def test_rehashed_trace_and_receipt_mutations(self):
        baseline = comparison()
        for mutation in ("proof", "budget", "trace", "source", "kernel", "receipt", "pins", "same_goal",
                         "refusal", "replaced_source", "grant", "request", "approval", "rejection_source"):
            request = deepcopy(baseline)
            row = request["observations"][1]
            t, r = row["trace"], row["receipt"]
            if mutation == "proof":
                r["proof"] = ["changed"]
            if mutation == "budget":
                t["events"][0]["limit"] += 1
            if mutation == "trace":
                row["trace_digest"] = key("wrong")
            if mutation == "source":
                row["source"] = key("wrong")
            if mutation == "kernel":
                r["modules"]["NyUse"]["kernel"] = "NyProof"
            if mutation == "receipt":
                row["receipt_digest"] = key("wrong")
            if mutation == "pins":
                r["pins"]["release"]["platform"] = "other"
            if mutation == "same_goal":
                t["initial"][0]["target"] = "other"
            if mutation == "refusal":
                r["refusal"]["kind"] = "timeout"
            if mutation == "rejection_source":
                r["refusal"]["source"] = key("changed")
            if mutation == "replaced_source":
                row["source"] = r["modules"]["NyProof"]["source"] = key("changed")
            if mutation == "grant":
                r["grants_reuse"] = True
            if mutation == "request":
                r["request"] = key("wrong")
            if mutation == "approval":
                r["approval"] = key("wrong")
            if mutation != "trace":
                row["trace_digest"] = key(t)
            if mutation != "receipt":
                row["receipt_digest"] = key(r)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                controls.run(request)

    def test_rehashing_does_not_repair_contradictory_evidence(self):
        baseline = comparison()
        for path, value in [(("dependencies",), None), (("refusal", "diagnostic"), "timeout"),
                            (("modules", "NyUse", "values", "nyReceived"), []),
                            (("modules", "NyProof", "exports"), {}),
                            (("modules", "NyProof", "exports", "nyAnswer", "axioms"), ["sorryAx"]),
                            (("modules", "NyUse", "imports"), []), (("pins", "observer"), key("changed"))]:
            original = deepcopy(baseline)
            row = original["observations"][0]
            here = row["receipt"]
            for name in path[:-1]:
                here = here[name]
            here[path[-1]] = value
            row["receipt_digest"] = key(row["receipt"])
            with self.subTest(path=path), self.assertRaises(ValueError):
                controls.run(original)

    def test_repeated_target_retained_without_new_trial_claim(self):
        plan = controls.example()
        plan["cases"].append(dict(deepcopy(plan["cases"][0]), id="renamed"))
        layout = controls.run(plan)
        self.assertEqual(layout["repeated"], {"renamed": "interval"})
        self.assertEqual(len(layout["arms"]), 14)
        records = [synthetic(a, "found" if a["case"] == "interval" else "stopped")
                   for a in layout["arms"]]
        result = controls.run(dict(plan, op="compare", expected=layout["head"], observations=records))
        self.assertEqual(result["evidence"], key(records))
        self.assertEqual(result["repeated"], layout["repeated"])
        self.assertFalse(result["sealed_trial"])
        self.assertEqual(result["flags"]["typed"], "incomplete")
