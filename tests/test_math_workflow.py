"""Exercise the public mathematics workflow from an unrelated directory in either install layout."""

from hashlib import sha256
from itertools import combinations, permutations
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SKILLS = Path(__file__).resolve().parents[1] / "skills"
FAMILIES = {"Mathematical research", "Finite structures and games", "Number theory",
            "Algebra and geometry", "Analysis and dynamics", "Logic and foundations"}
CASES = json.loads((Path(__file__).parent / "routing/cases.json").read_bytes())


class MathematicsWorkflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.tools = SKILLS / "engineering-mode/scripts"
        self.planner = SKILLS / "plan-proof-reductions"
        self.plan = self.planner / "examples/ramsey.json"
        self.records = self.planner / "examples/reviewed.json"
        self.search = SKILLS / "search-formal-proofs/scripts/search.py"
        self.checker = self.tools / "science.py"

    def cli(self, script, *args, code=0):
        proc = subprocess.run([sys.executable, "-IB", script, *args], cwd=self.work,
                              text=True, capture_output=True, timeout=25)
        self.assertEqual(proc.returncode, code, (script, args, proc.stderr, proc.stdout[:500]))
        self.assertNotIn("Traceback", proc.stderr)
        if code and script != self.checker:
            self.assertFalse(proc.stdout)
            self.assertTrue(proc.stderr.strip())
            return proc.stderr
        return json.loads(proc.stdout)

    def test_all_examples_and_guide_links(self):
        refs = self.tools.parent / "references"
        reg = json.loads((refs / "decision-registry.json").read_bytes())
        names = {key for key, row in reg["decisions"].items() if row["family"] in FAMILIES}
        self.assertEqual(names, {c["route"][0] for k, c in CASES.items() if k.startswith("math-")})
        workflow = refs / "mathematics.md"
        docs = [workflow, self.planner / "references/plan.md"]
        for name in sorted(names):
            with self.subTest(name=name):
                self.assertIn(f"../../{name}/SKILL.md", workflow.read_text())
                guide = SKILLS / name / "SKILL.md"
                self.assertIn("references/mathematics.md", guide.read_text())
                docs.append(guide)
                entry = self.cli(self.tools / "route.py", "show", name)
                example = entry["tool_notes"][0]["example"]
                self.assertEqual(example[:2], ["python3", "-IB"])
                expected = SKILLS / name / "scripts" / reg["decisions"][name]["assets"][0]
                self.assertTrue(Path(example[2]).samefile(expected), (example[2], expected))
                self.assertTrue(self.cli(*example[2:]))
        for doc in docs:
            for dest in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
                if not dest.startswith(("https://", "#")):
                    self.assertTrue((doc.parent / dest.split("#")[0]).is_file(), (doc, dest))
        self.assertEqual(list(self.work.iterdir()), [])

    def test_routing_composes_only_for_confirmed_decisions(self):
        def required(*facts):
            args = [item for f in facts for item in ("--fact", f)]
            result = self.cli(self.tools / "route.py", "plan", "--json", "--limit", "0", *args)
            self.assertFalse(result["unapplied_facts"])
            return result["required"]

        solo = required("proof-reduction")
        self.assertEqual(solo, ["plan-proof-reductions"])
        team = required("proof-reduction", "delegate")
        self.assertCountEqual(team, solo + ["coordinate-workers", "compose-guarantees"])
        for fact, skill in [("proof-search", "search-formal-proofs"),
                            ("certificate-lift", "lift-computational-certificates")]:
            both = required(fact)
            self.assertCountEqual(both, [skill, "formalize-mathematics"])
            self.assertEqual(both[0], skill)
        self.assertCountEqual(required("problem-status"), ["resolve-problem-status", "map-prior-art"])
        self.assertCountEqual(required("formal-prerequisites", "auxiliary-lemma", "proof-transfer"),
                              ["map-formal-prerequisites", "synthesize-auxiliary-lemmas", "transfer-proof-methods"])

    def test_discovery_examples_include_near_misses(self):
        def example(skill):
            return self.cli(SKILLS / skill / "scripts/example.py")

        scope = example("resolve-problem-status")
        self.assertEqual([scope[str(i)]["status"] for i in range(2, 7)],
                         ["reported proof", "reported proof", "disputed", "reported refutation", "unassessed"])
        self.assertCountEqual(scope["4"]["reports"], ["Theorem A", "Example B"])
        self.assertEqual(example("map-formal-prerequisites"),
                         {"cancel": ["nonzero"], "add": [], "halve": "type mismatch", "classify": "unlocated"})
        rows = example("synthesize-auxiliary-lemmas")
        self.assertEqual([row["coefficients"] for row in rows if row["passes_second"]], [[1, 1, -1]])
        self.assertEqual(len(rows), 4)
        for row in rows:
            a, b, c = row["coefficients"]
            u, v, w = row["defect"]
            for x in range(-3, 4):
                for y in range(-3, 4):
                    actual = a*y*y + b*y*(x+y) + c*(x+y)**2 + a*x*x + b*x*y + c*y*y
                    self.assertEqual(actual, u*x*x + v*x*y + w*y*y)
        self.assertEqual(example("transfer-proof-methods"), {"basis_passes": True, "violations": [[0, 0], [1, 1]]})
        self.assertEqual(example("lift-computational-certificates"),
                         {"avoiding": [1, 1, 2, 6, 18, 12, 0], "cycle_violation": None, "damaged_violation": [0, 2, 4]})

    def test_search_replay_fails_on_a_plausible_substitution(self):
        problem = SKILLS / "formalize-mathematics/examples/problem.json"
        self.assertIn("unresolved", self.cli(self.search, problem, "--depth", "1", code=1))
        term = self.cli(self.search, problem, "--depth", "2")
        evidence = self.work / "term.json"
        evidence.write_text(json.dumps(term))
        result = self.cli(self.checker, "formalize-mathematics", problem, evidence)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["problem_sha256"], sha256(problem.read_bytes()).hexdigest())
        self.assertEqual(result["evidence_sha256"], sha256(evidence.read_bytes()).hexdigest())
        changed = self.work / "changed.json"
        changed.write_text('{"premises":[["imp","P","Q"],["imp","Q","R"]],"goal":["imp","P","S"]}')
        stale = self.cli(self.checker, "formalize-mathematics", changed, evidence, code=1)
        self.assertEqual(stale["status"], "unresolved")
        evidence.write_text('{"proof":["intro","P",["apply",["hyp",1],["hyp",2]]]}')
        missing = self.cli(self.checker, "formalize-mathematics", problem, evidence, code=1)
        self.assertIn("antecedent", missing["details"]["reason"])
        evidence.write_text('{"proof":["hyp",0]}')
        bad = self.cli(self.checker, "formalize-mathematics", problem, evidence, code=1)
        self.assertEqual(bad["status"], "unresolved")
        self.assertIn("exact frozen goal", bad["details"]["reason"])

    def test_three_atom_search_against_all_boolean_valuations(self):
        # In this fragment a reachable atom has a simple path of at most two edges.
        # A missing path has a countermodel. This oracle never traverses the implication graph.
        search = run_path(str(self.search))["search"]
        science = SimpleNamespace(**run_path(str(self.checker)))
        with patch.dict(sys.modules, {"science": science}):
            check, _ = science.load_checker("formalize-mathematics")

        def holds(formula, model):
            if isinstance(formula, str):
                return formula in model
            return formula[1] not in model or formula[2] in model

        def subsets(items):
            for size in range(len(items) + 1):
                yield from combinations(items, size)

        models = list(subsets("ABC"))
        pool = list("ABC") + [["imp", a, b] for a, b in permutations("ABC", 2)]
        verified = rejected = 0
        for premises in subsets(pool):
            possible = [m for m in models if all(holds(p, m) for p in premises)]
            for goal in pool + [["imp", a, a] for a in "ABC"]:
                problem = {"premises": list(premises), "goal": goal}
                term = search(problem, 2)
                if all(holds(goal, model) for model in possible):
                    self.assertIsNotNone(term, problem)
                    self.assertEqual(check(problem, term)[0], "verified", problem)
                    verified += 1
                else:
                    self.assertIsNone(term, problem)
                    rejected += 1
        self.assertEqual((verified, rejected), (5280, 864))

    def test_search_boundaries_and_invalid_premises(self):
        problem, term = self.work / "problem.json", self.work / "term.json"
        arrow = ["imp", "P", "Q"]
        chain = [["imp", f"P{i}", f"P{i+1}"] for i in range(39)]
        for premises, target, depth in [([arrow], arrow, 0), ([], ["imp", "P", "P"], 0),
                                        (["A", ["imp", "A", "B"]], "B", 1),
                                        (chain, ["imp", "P0", "P39"], 39)]:
            problem.write_text(json.dumps({"premises": premises, "goal": target}))
            proof = self.cli(self.search, problem, "--depth", str(depth))
            term.write_text(json.dumps(proof))
            self.assertEqual(self.cli(self.checker, "formalize-mathematics", problem, term)["status"], "verified")
        self.cli(self.search, problem, "--depth", "38", code=1)
        self.cli(self.search, problem, "--depth", "40", code=2)
        problem.write_text('{"premises":[["imp","A","B"],["imp","B","A"],"A"],"goal":"C"}')
        self.cli(self.search, problem, code=1)
        for bad in ['{"premises":[],"goal":"X","goal":"X"}', '{"premises":["P",null],"goal":"P"}',
                    '{"goal":"A","premises":[["imp","X",["imp","Y","Z"]]]}', " " * 65537]:
            problem.write_text(bad)
            self.cli(self.search, problem, code=2)

    def test_solo_partition_and_reviewed_handoff(self):
        planner = self.planner / "scripts/plan.py"
        solo = self.cli(planner, self.plan)
        self.assertEqual([(j["node"], j["lane"]) for j in solo["jobs"]], [("exhaustion", 0), ("fan", 0), ("lower", 0)])
        parallel = self.cli(planner, self.plan, "--lanes", "3")
        self.assertEqual([j["lane"] for j in parallel["jobs"]], [0, 1, 2])
        self.assertEqual(solo["jobs"], [dict(j, lane=0) for j in parallel["jobs"]])
        evidence = sha256((SKILLS / "lift-computational-certificates/references/Ramsey33.lean").read_bytes()).hexdigest()
        self.assertEqual(json.loads(self.plan.read_bytes())["context"], evidence)
        join = self.cli(planner, self.plan, "--records", self.records)
        self.assertEqual(join["state"], "work")
        self.assertEqual([j["node"] for j in join["jobs"]], ["threshold"])
        self.assertEqual(join["jobs"][0]["premises"], {"fan": evidence, "lower": evidence})
        records = json.loads(self.records.read_bytes())
        changed = self.work / "reviews.json"
        for rows, diagnostic in [(records + records[:1], "conflicting"),
                                 ([dict(records[0], ticket="f"*64)], "stale"),
                                 ([dict(records[0], disposition="proved")], "disposition")]:
            changed.write_text(json.dumps(rows))
            self.assertIn(diagnostic, self.cli(planner, self.plan, "--records", changed, code=2))
        changed.write_text('{"version":1,"version":2}')
        self.assertIn("duplicate", self.cli(planner, changed, code=2))
        for args in [("--lanes", "0"), ("--lanes", "2", "--lanes", "3"),
                     ("--records", self.records, "--records", changed)]:
            self.cli(planner, self.plan, *args, code=2)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--skills":
        SKILLS = Path(sys.argv[2]).resolve()
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        unittest.main()
