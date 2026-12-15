"""Exercise the computer science routes, tools and proof handoff in either installed layout."""

from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    ROOT = Path(sys.argv[2]).resolve()
ROUTER = ROOT / "engineering-mode/scripts/route.py"
API = run_path(str(ROUTER))
DATA, REV = API["REG"]["load"]()
SEARCH = API["Search"](DATA)
FACTS = {
    "model-simulation": "verify-model-simulations",
    "amortized-cost": "derive-amortized-bounds",
    "automata-words": "analyze-automata-and-words",
    "proof-barrier": "audit-proof-barriers",
    "graph-decomposition": "derive-graph-decompositions",
    "algebraic-algorithm": "verify-algebraic-algorithms",
    "derandomization": "construct-derandomizations",
    "circuit-lower-bound": "prove-circuit-lower-bounds",
    "communication-bound": "prove-communication-bounds",
    "cryptographic-reduction": "verify-cryptographic-reductions",
}
EXTENSIONS = {
    "reduction-chain": ("prove-complexity-bounds", "reduction-chains"),
    "finite-cutoff": ("analyze-minimal-counterexamples", "cutoffs"),
    "geometric-construction": ("certify-geometric-realizations", "construction-cost"),
    "effective-arithmetic": ("prove-arithmetic-reductions", "effective-arithmetic"),
    "normalization": ("develop-mathematical-theory", "normalization"),
    "quantum-computation": ("verify-model-simulations", "quantum-computation"),
}


class ComputerScienceWorkflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def run_json(self, script, *args, code=0):
        result = subprocess.run([sys.executable, "-IB", script, *args], cwd=self.work,
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, code, (script, args, result.stderr))
        if code:
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        return json.loads(result.stdout)

    def test_roadmap_requests_and_spelling(self):
        cases = json.loads((HERE / "routing/computer-science.json").read_bytes())
        self.assertEqual(len({row["request"] for row in cases}), 55)
        self.assertEqual(sum(row["decision"] is None for row in cases), 1)
        for case in cases:
            query, decision = case["request"], case["decision"]
            with self.subTest(query=query):
                result = API["plan"](DATA, REV, query, search=SEARCH)
                self.assertFalse(result["required"])
                names = [r["skill"] for r in result["inspect"]]
                if decision:
                    self.assertIn(decision, names[:2], names)
                else:
                    self.assertEqual((result["state"], names), ("ordinary", []))
        for variants, owner in [
            (("Černý", "Cerny", "Černý"), "analyze-automata-and-words"),
            (("AC^0", "AC⁰", "AC0"), "prove-circuit-lower-bounds"),
            (("P ≠ NP", "P!=NP", "P vs NP"), "audit-proof-barriers"),
            (("sort X + Y", "sort X+Y"), "derive-amortized-bounds"),
        ]:
            for text in variants:
                query = f"Does a proof of {text} relativize?" if owner == "audit-proof-barriers" else text
                with self.subTest(query=query):
                    self.assertEqual(API["plan"](DATA, REV, query, search=SEARCH)["inspect"][0]["skill"], owner)

    def test_incidental_terms_and_mixed_decisions(self):
        for query in [
            "Proofread the paragraph on circuit complexity and natural proofs.",
            "Translate the algorithm into French.",
            "Fix the alignment of the clique-width heading.",
            "Can the model cache an old row from this database tree?",
            "Decide whether the circuit breaker should retry an HTTP request.",
            "Update the keys used to authorize a database connection.",
            "How can we normalize phone numbers in the new form?",
            "How many queries must a decision tree make to one input?",
        ]:
            with self.subTest(query=query):
                result = API["plan"](DATA, REV, query, search=SEARCH)
                self.assertTrue(set(FACTS.values()).isdisjoint(
                    result["required"] + [r["skill"] for r in result["inspect"]]))
        query = "Decide if there is a DFA reset word. Then check the amortized cost of our splay tree."
        result = API["plan"](DATA, REV, query, search=SEARCH, limit=2)
        self.assertCountEqual([r["skill"] for r in result["inspect"]],
                              ["analyze-automata-and-words", "derive-amortized-bounds"])
        result = API["plan"](DATA, REV, "Inspect the result.", search=SEARCH,
                             signal="Use prove-circuit-lower-bounds. Use audit-proof-barriers.")
        self.assertEqual(result["required"], [])
        self.assertEqual(result["gate_args"], [])

    def test_confirmations_assign_the_right_guides(self):
        directory = self.run_json(ROUTER, "catalog", "--json")
        groups = directory["views"]["Theoretical computer science"]
        self.assertCountEqual([n for group in groups.values() for n in group], FACTS.values())
        self.assertFalse(directory["unavailable"])
        index = json.loads((ROOT / "engineering-mode/references/skill-routes.json").read_bytes())
        for name in FACTS.values():
            neighbors = [k for k, row in DATA["decisions"].items()
                         if k not in FACTS.values() and name in row["instead"]]
            self.assertTrue(neighbors, name)
            for neighbor in neighbors:
                self.assertIn(f"`{name}`", index[neighbor]["distinguish"], neighbor)
        expected = {**FACTS, **{k: v[0] for k, v in EXTENSIONS.items()},
                    "query-lifting": "prove-communication-bounds"}
        for fact, owner in expected.items():
            with self.subTest(fact=fact):
                plan = self.run_json(ROUTER, "plan", "--fact", fact, "--limit", "0", "--json")
                self.assertFalse(plan["unapplied_facts"])
                needed = [owner]
                if fact in ("query-lifting", "quantum-computation"):
                    needed.append("prove-complexity-bounds")
                self.assertCountEqual(plan["required"], needed)
                self.assertEqual(plan["gate_args"], [a for n in plan["required"] for a in ("--require", n)])
                self.assertFalse(plan["inspect"])
                if fact in EXTENSIONS:
                    ref = EXTENSIONS[fact][1]
                    decision, = [r for r in plan["decisions"] if r["skill"] == owner]
                    path = f"{owner}/references/{ref}.md"
                    self.assertEqual(decision["extensions"][fact], dict(
                        reference=path, sha256=sha256((ROOT / path).read_bytes()).hexdigest(),
                        example=f"{owner}/scripts/{ref.replace('-', '_')}.py"))
                    self.assertIn(path, API["open_guide"](DATA, owner, ROOT))

    def test_missing_reference_cannot_pass_as_a_complete_installation(self):
        partial = self.work / "partial"
        name = "verify-model-simulations"
        shutil.copytree(ROOT / name, partial / name)
        (partial / name / "references/quantum-computation.md").unlink()
        # The guide and both examples survived. The procedure itself is missing.
        with self.assertRaisesRegex(FileNotFoundError, "quantum-computation.md"):
            API["plan"](DATA, REV, "", root=partial, facts=["model-simulation"])
        self.assertIn("quantum-computation.md", API["catalog"](DATA, partial)["unavailable"][name])

    def test_installed_examples_and_reference_links(self):
        guide = ROOT / "engineering-mode/references/computer-science.md"
        docs = {guide}
        scripts = [(n, "example") for n in FACTS.values()]
        for owner, ref in EXTENSIONS.values():
            page = ROOT / owner / f"references/{ref}.md"
            docs.add(page)
            self.assertIn(f"references/{ref}.md", (ROOT / owner / "SKILL.md").read_text())
            self.assertIn(f"../../{owner}/references/{ref}.md", guide.read_text())
            scripts.append((owner, ref.replace("-", "_")))
        outputs = {}
        for name, stem in scripts:
            with self.subTest(name=name, example=stem):
                docs.add(ROOT / name / "SKILL.md")
                if name in FACTS.values():
                    self.assertIn(f"../../{name}/SKILL.md", guide.read_text())
                    self.assertIn("references/computer-science.md", (ROOT / name / "SKILL.md").read_text())
                file = f"{name}/scripts/{stem}.py"
                info = self.run_json(ROUTER, "show", name)
                self.assertEqual(info["tools"][file], sha256((ROOT / file).read_bytes()).hexdigest())
                command, = [t["example"] for t in info["tool_notes"] if t["path"] == file]
                self.assertEqual(command[:2], ["python3", "-IB"])
                self.assertTrue(Path(command[2]).samefile(ROOT / file))
                outputs[name, stem] = self.run_json(*command[2:])
                self.assertTrue(outputs[name, stem])
        self.assertEqual(len(outputs), 16)
        self.assertEqual(outputs["derive-amortized-bounds", "example"]["restarts"]["advances"], 33)
        self.assertEqual(outputs["analyze-automata-and-words", "example"]["common"], "baab")
        self.assertIsNone(outputs["verify-model-simulations", "quantum_computation"]["relative"]["work"])
        for doc in docs:
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
                if not link.startswith(("https://", "#")):
                    self.assertTrue((doc.parent / link.split("#")[0]).is_file(), (doc, link))
        self.assertEqual(list(self.work.iterdir()), [])

    def test_failed_pair_lemma_keeps_independent_route_open(self):
        planner = ROOT / "plan-proof-reductions/scripts/plan.py"
        automata = ROOT / "analyze-automata-and-words"
        plan = automata / "examples/reset.json"
        records = automata / "examples/reviewed.json"
        source = automata / "references/ResetRoutes.lean"
        digest = sha256(source.read_bytes()).hexdigest()
        original = json.loads(plan.read_bytes())
        self.assertEqual(original["context"], digest)
        self.assertEqual({r["evidence"] for r in json.loads(records.read_bytes())}, {digest})
        for node in original["nodes"].values():
            self.assertIn(node["skill"], DATA["decisions"])
        first = self.run_json(planner, plan)
        split = self.run_json(planner, plan, "--lanes", "3")
        self.assertEqual({j["node"] for j in first["jobs"]},
                         {"compose-pairs", "short-pairs", "spend-potential", "find-potential"})
        self.assertCountEqual([dict(j, lane=0) for j in split["jobs"]], first["jobs"])
        reviewed = self.run_json(planner, plan, "--lanes", "3", "--records", records)
        self.assertEqual([r["node"] for r in reviewed["blocked"]], ["short-pairs"])
        self.assertEqual(set(reviewed["candidates"]), {"compose-pairs", "spend-potential"})
        self.assertEqual([j["node"] for j in reviewed["jobs"]], ["find-potential"])
        self.assertEqual(reviewed["state"], "work")
        stale = self.work / "stale.json"
        stale.write_text(json.dumps(dict(original, context="0"*64)))
        self.assertIn("stale ticket", self.run_json(planner, stale, "--records", records, code=2))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]] if sys.argv[1:2] == ["--skills"] else None)
