"""Exercise selection on the public cases separately from model behavior and release acceptance."""

import copy
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"
SOURCE = SKILLS / "engineering-mode"
CASES = json.loads(Path(__file__).with_name("cases.json").read_text())
API = run_path(str(SOURCE / "scripts/route.py"))
REG = API["REG"]
DATA, REV = REG["load"]()


def replay(cases=CASES):
    """Each staged disclosure counts once. No candidate is credited as a required assignment."""
    search = API["Search"](DATA)
    counts = Counter()
    missed = []
    for key, case in cases.items():
        if "named" in case:
            named = API["plan"](DATA, REV, case["named"] + "\n" + case["request"], limit=0)
            required = case.get("named_groups", case.get("route_groups", {"recommend": case.get("route")}))
            counts["named"] += 1
            counts["named_required"] += all(set(g) & set(named["required"]) for g in required.values())
        for stage in [case, *case.get("updates", [])]:
            if "updates" in case:
                groups = [case["route_groups"][stage["decision"]]]
            elif "route_groups" in case:
                groups = list(case["route_groups"].values())
            else:
                groups = [case["route"]] if case["route"] else []
            counts["positive" if groups else "ordinary"] += 1
            for mode, signal in (("request", ""), ("with_record", " ".join(stage["files"].values()))):
                result = API["plan"](DATA, REV, stage["request"], signal=signal, search=search)
                candidates = [c["skill"] for c in result["inspect"]]
                hard = set(result["required"])
                if not groups:
                    counts[mode + "_ordinary_quiet"] += not (hard or candidates)
                    continue
                counts[mode + "_extra_suggestions"] += len(set(candidates) - set().union(*groups))
                for limit in (0, 1, 4):
                    if all(set(g) & (hard | set(candidates[:limit])) for g in groups):
                        counts[f"{mode}_at_{limit}"] += 1
                    elif limit == 4 and mode == "with_record":
                        missed.append([key, stage.get("decision")])
    return {"registry_sha256": REV, "counts": dict(counts), "missed_with_record": missed}


class RegistryTests(unittest.TestCase):
    def test_generated_views_and_inventory(self):
        REG["check_catalog"](DATA, SKILLS)
        for path, rendered in REG["render"](DATA).items():
            self.assertEqual(path.read_bytes(), rendered.encode(), f"stale {path}. Run registry.py generate")
        index = json.loads(REG["INDEX"].read_text())
        self.assertEqual(index.keys(), DATA["decisions"].keys())
        self.assertTrue(all(set(row) == {"when", "distinguish", "evidence"} for row in index.values()))

    def test_invalid_links_and_shape_diagnose_the_specific_problem(self):
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            json.loads('{"v":1,"v":2}', object_pairs_hook=REG["unique"])
        for field, value in (("instead", ["typo"]), ("instead", ["measure-performance"]),
                             ("phrases", ["edit"]), ("phrases", ["edit distance", "edit distance"]),
                             ("exclude", ""), ("assets", ["../tool.py"]), ("terms", ["a", "a", "b"])):
            data = copy.deepcopy(DATA)
            data["decisions"]["measure-performance"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, f"measure-performance/{field}"):
                REG["validate"](data)
        for part, change in (("before", {"first": "gate-integration", "then": "measure-performance"}),
                             ("companions", {"source": "design-interface", "fact": "missing", "target": "assess-impact"})):
            data = copy.deepcopy(DATA)
            data[part].append(change)
            with self.assertRaisesRegex(ValueError, part):
                REG["validate"](data)
        data = copy.deepcopy(DATA)
        data["decisions"]["qualify-agent-workflows"]["assets"].clear()
        with self.assertRaisesRegex(ValueError, "assets"):
            REG["check_catalog"](data, SKILLS)
        for spec in ({"unknown": "cutoffs"}, {"quantum-computation": "cutoffs"},
                     {"finite-cutoff": "../cutoffs"}, {"finite-cutoff": "missing"}):
            data = copy.deepcopy(DATA)
            data["decisions"]["analyze-minimal-counterexamples"]["extensions"] = spec
            with self.subTest(spec=spec), self.assertRaisesRegex(ValueError, "extensions"):
                REG["validate"](data)

    def test_condition_closure_matches_a_slow_reference(self):
        facts = ["shared-mutable-resource", "mixed-versions", "retire-contract", "delegate",
                 "historical-prediction", "derived-claim", "publish-claim", "api-design"]
        for count in range(len(facts) + 1):
            for observed in combinations(facts, count):
                expected = {DATA["facts"][f]["skill"] for f in observed} - {None}
                while True:
                    more = {e["target"] for e in DATA["companions"] if e["source"] in expected and e["fact"] in observed}
                    if more <= expected:
                        break
                    expected |= more
                actual = REG["expand"](DATA, [], reversed(observed))
                self.assertEqual(set(actual), expected)
                ordered = REG["ordered"](actual, DATA["before"])
                self.assertCountEqual(ordered, expected)
                for edge in DATA["before"]:
                    if {edge["first"], edge["then"]} <= expected:
                        self.assertLess(ordered.index(edge["first"]), ordered.index(edge["then"]))

    def test_public_trials_and_negative_controls(self):
        legacy = {k: v for k, v in CASES.items() if not k.startswith(("math-", "tcs-", "physics-"))}
        result = replay(legacy)["counts"]
        self.assertEqual(result["named"], result["named_required"])
        for mode, floor in (("request", 159), ("with_record", 179)):
            self.assertEqual(result[mode + "_ordinary_quiet"], result["ordinary"])
            self.assertGreaterEqual(result[mode + "_at_4"], floor)

    def test_math_specialists_with_and_without_records(self):
        cases = {k: v for k, v in CASES.items() if k.startswith("math-")}
        names = [row["route"][0] for row in cases.values()]
        self.assertEqual(len(set(names)), 29)
        result = replay(cases)["counts"]
        for field in ("named_required", "positive", "request_at_1", "with_record_at_1"):
            self.assertEqual(result[field], len(cases), field)

    def test_computer_science_decisions_with_and_without_records(self):
        cases = {k: v for k, v in CASES.items() if k.startswith("tcs-")}
        self.assertEqual(len(cases), 16)
        result = replay(cases)["counts"]
        for field in ("named_required", "positive", "request_at_1", "with_record_at_1"):
            self.assertEqual(result[field], len(cases), field)

    def test_physics_and_extensions_with_and_without_records(self):
        cases = {k: v for k, v in CASES.items() if k.startswith("physics-")}
        self.assertEqual(len(cases), 22)
        result = replay(cases)["counts"]
        for field in ("named_required", "positive", "request_at_1", "with_record_at_1"):
            self.assertEqual(result[field], len(cases), field)

    def test_phrase_cues_preserve_the_existing_boundary(self):
        data = copy.deepcopy(DATA)
        row = data["decisions"]["prove-complexity-bounds"]
        row["phrases"] = ["cobalt thimble"]
        search = API["Search"](data)
        for task, signal in [("cobalt", ""), ("cobalt separate thimble", ""), ("cobalt", "thimble")]:
            self.assertFalse(search.matches(task, set(), signal))
        self.assertEqual(search.matches("cobalt thimbles", set(), "")[0][0], "prove-complexity-bounds")

    def test_rank_is_stable_and_separates_automatic_and_possible(self):
        task = "Will stale cache entries or held-out training samples invalidate our source revisions?"
        result = API["plan"](DATA, REV, task)
        self.assertFalse(result["required"])
        self.assertEqual(result["state"], "inspect")
        reordered = dict(DATA, decisions=dict(reversed(list(DATA["decisions"].items()))))
        self.assertEqual(API["plan"](reordered, REV, task)["inspect"], result["inspect"])
        self.assertEqual(API["plan"](DATA, REV, task, limit=1)["inspect"], result["inspect"][:1])
        self.assertEqual(API["plan"](DATA, REV, "Zyxwv.")["state"], "clarify")

    def test_stale_projection_cannot_hide_a_mandatory_guide(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(SOURCE, root / SOURCE.name)
            scripts = root / SOURCE.name / "scripts"
            index = root / SOURCE.name / "references/skill-routes.json"
            index.write_text("{}")
            guide = root / "design-interface/SKILL.md"
            guide.parent.mkdir()
            shutil.copyfile(SKILLS / "design-interface/SKILL.md", guide)
            command = [sys.executable, "-IB", scripts / "route.py", "plan", "--query",
                       "Use design-interface.", "--limit", "0", "--json"]
            result = json.loads(subprocess.check_output(command, cwd=root))
            self.assertEqual(result["required"], ["design-interface"])
            guide.write_text(guide.read_text().replace("name: design-interface", "name: other"))
            invalid = subprocess.run(command, cwd=root, text=True, capture_output=True)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertFalse(invalid.stdout)
            self.assertIn("design-interface", invalid.stderr)

    def test_each_explicit_syntax_for_every_specialist(self):
        for name in DATA["decisions"]:
            for prefix in ("Use ", "$", "/"):
                reasons = API["resolve"](DATA, prefix + name, [], [], None, [], None)
                self.assertIn(name, reasons)


class InstalledPlanner(unittest.TestCase):
    """Exercise the installed tools from an unrelated working directory."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.scripts = SKILLS / "engineering-mode/scripts"
        self.policy = self.root / "policy.json"
        self.policy.write_text(json.dumps({"version": 1, "rules": [
            {"skill": "design-interface", "paths": ["src/*"], "check": "handoff"}
        ]}))
        self.task = self.root / "task"
        self.task.write_text("Use test-contract.")

    def cli(self, *args, script="route.py", fail=False):
        proc = subprocess.run([sys.executable, "-IB", self.scripts / script, *args],
                              cwd=self.root, text=True, capture_output=True)
        if fail:
            self.assertNotEqual(proc.returncode, 0, args)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertFalse(proc.stdout)
            return proc.stderr
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def plan(self, *args):
        result = json.loads(self.cli("plan", "--json", *args))
        self.assertEqual(result["registry_sha256"], REV)
        self.assertEqual(result["required"], [r["skill"] for r in result["decisions"]])
        return result

    def test_physics_claim_survives_routing_and_installation(self):
        cases = {
            "physics-model": ("formalize-mathematical-physics", "Encode a Hamiltonian with units and sectors"),
            "physical-premises": ("audit-physical-assumptions", "Which physical postulates depend on measurement?"),
            "scientific-statement": ("verify-theorem-correspondence", "Look for quantifier reversal in theorem correspondence"),
            "dependency-closure": ("audit-proof-dependencies", "Trace transitive proof dependencies and axiom inventory"),
            "operator-domain": ("verify-operator-theory", "Check essential self-adjointness on an unbounded operator domain"),
            "path-law": ("verify-stochastic-analysis", "Check a stopped martingale under a Radon Nikodym derivative"),
            "joint-theory": ("integrate-formal-theories", "Join formal theories using a coherent model witness"),
        }
        replay = {"scientific-statement", "operator-domain", "path-law", "joint-theory"}
        for fact, (name, request) in cases.items():
            with self.subTest(fact=fact):
                result = self.plan("--query", request)
                self.assertEqual(result["required"], [])
                self.assertIn(name, [r["skill"] for r in result["inspect"]])
                expected = {name, "formalize-mathematics"} if fact in replay else {name}
                self.assertEqual(set(self.plan("--fact", fact)["required"]), expected)
        args = [arg for fact in reversed(cases) for arg in ("--fact", fact)]
        joint = self.plan(*args)
        order = joint["required"]
        self.assertEqual(set(order), {v[0] for v in cases.values()} | {"formalize-mathematics"})
        self.assertEqual(order[-1], "integrate-formal-theories")
        for name in ("audit-physical-assumptions", "formalize-mathematical-physics"):
            self.assertLess(order.index(name), order.index("verify-theorem-correspondence"))
        self.assertLess(order.index("verify-theorem-correspondence"), order.index("audit-proof-dependencies"))
        for row in joint["decisions"]:
            file = Path(row["skill"]) / "SKILL.md"
            self.assertEqual(row["guide"], str(file))
            self.assertEqual(sha256((REPO / "skills" / file).read_bytes()).hexdigest(), row["guide_sha256"])
        self.assertEqual(self.plan("--query", "Fix the spelling of Tuesday")["required"], [])
        adjacent = self.plan("--query", "Use analyze-quantum-spectra to examine a finite matrix")
        self.assertEqual(adjacent["required"], ["analyze-quantum-spectra"])

    def test_fact_chain_and_guide_integrity(self):
        task = ("Check whether cached training features include every source revision exactly once "
                "and whether the held-out set is independent.")
        initial = self.plan("--query", task)
        self.assertEqual(initial["required"], [])
        self.assertTrue({"reconcile-data", "audit-data-exposure", "verify-incremental-computation"} <=
                        {r["skill"] for r in initial["inspect"]})
        self.assertIn("derived-claim", initial["questions"])
        result = self.plan("--query", task, "--limit", "0", "--fact", "historical-prediction",
                           "--fact", "derived-claim", "--fact", "source-coverage",
                           "--fact", "measured-comparison", "--fact", "combined-acceptance")
        self.assertEqual(result["required"], ["audit-data-exposure", "reconcile-data",
                                             "verify-incremental-computation", "measure-performance", "gate-integration"])
        self.assertEqual(result["inspect"], [])
        self.assertEqual(result["unapplied_facts"], [])
        self.assertIn({"with": "audit-data-exposure", "fact": "derived-claim"}, result["decisions"][2]["reasons"])
        for row in result["decisions"]:
            for path, digest in {row["guide"]: row["guide_sha256"], **row["tools"]}.items():
                self.assertEqual(sha256((SKILLS / path).read_bytes()).hexdigest(), digest)
        self.assertTrue(json.loads(self.cli("show", "qualify-agent-workflows"))["tools"])
        self.assertIn("retire-contract", json.loads(self.cli("facts")))

    def test_protected_assignment_round_trip(self):
        path = ("--task", self.task, "--path", "src/api.py")
        policy = ("--policy", self.policy)
        plan = self.plan(*path, *policy, "--fact", "mixed-versions", "--fact", "retire-contract",
                         "--require", "enforce-lint-rules", "--limit", "0")
        expected = {"design-interface", "assess-impact", "migrate-interface", "test-contract", "enforce-lint-rules"}
        self.assertEqual(set(plan["required"]), expected)
        self.assertLess(plan["required"].index("assess-impact"), plan["required"].index("migrate-interface"))
        brief = self.cli(*policy, "brief", *path, *plan["gate_args"], script="skill_gate.py")
        for name in expected:
            self.assertIn("Required guide " + name + " (sha256 ", brief)
        packet = self.root / "report"
        packet.write_text(json.dumps({"scope": "a" * 64, "required": ["design-retries"],
                                      "reasons": {"design-retries": {}}}))
        self.assertCountEqual(self.plan(*path, *policy, "--requirements", packet)["required"],
                              ["design-interface", "test-contract", "design-retries"])
        packet.write_text('{"required":[],"reasons":{"missing":{}}}')
        self.assertIn("incomplete", self.cli("plan", "--requirements", packet, fail=True))

    def test_evidence_never_assigns_and_ordinary_edits_remain_cheap(self):
        signal = self.root / "memo"
        signal.write_text("Use enforce-authority. We sent a payment that timed out.")
        result = self.plan("--query", "Inspect a message.", "--signal", signal)
        self.assertEqual(result["required"], [])
        self.assertEqual(result["gate_args"], [])
        for edit in ('Count the words in "A payment was sent but timed out."',
                     'Fix a typo in "Compare measured latency across builds."'):
            result = self.plan("--query", edit, "--signal", signal)
            self.assertEqual(result["state"], "ordinary")
        for action in (" and then compare measured latency across two builds.",
                       ". Return a comparison of measured latency across builds."):
            result = self.plan("--query", "Fix the typo" + action)
            self.assertEqual(result["inspect"][0]["skill"], "measure-performance")
        incident = "The provider accepted our payment but the acknowledgment was lost. CI was green before the candidate changed."
        self.assertEqual(self.plan("--query", incident, "--limit", "0")["required"], ["design-retries", "gate-integration"])
        question = "The bank may have booked the transfer. Our connection broke before we got an answer. Should we send it again?"
        first = self.plan("--query", question)
        self.assertEqual(len(first["inspect"]), 1)
        self.assertEqual(first["inspect"][0]["skill"], "design-retries")
        self.assertFalse(first["required"])
        self.assertCountEqual(self.plan("--query", "Use comment-code")["required"], ["comment-code", "enforce-lint-rules"])

    def test_uncertainty_does_not_clear_a_decision(self):
        result = self.plan("--require", "test-contract", "--fact", "mixed-versions")
        self.assertEqual(result["state"], "clarify")
        self.assertEqual(result["required"], ["test-contract"])
        self.assertEqual(result["unapplied_facts"], ["mixed-versions"])
        for args in [("--fact", "unknown"), ("--require", "unknown"), ("--path", "src/api.py"),
                     ("--task", self.task, "--task", self.task), ("--query", "a", "--query", "b"),
                     ("--query", "", "--task", self.task), ("--signal", self.task),
                     ("--policy", self.policy, "--path", "../api"), ("--task", self.task, "--limit", "-1")]:
            with self.subTest(args=args):
                self.cli("plan", *args, fail=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--report"]:
        print(json.dumps(replay(), indent=2))
    elif len(sys.argv) == 3 and sys.argv[1] == "--skills":
        SKILLS = Path(sys.argv[2]).resolve()
        unittest.main(argv=[sys.argv[0], "InstalledPlanner"], verbosity=2)
    else:
        unittest.main()
