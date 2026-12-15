"""Check the public planner, guide handoffs and resumed proof on either install."""

from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    ROOT = Path(sys.argv[2]).resolve()
    del sys.argv[1:]
ROUTER = ROOT / "engineering-mode/scripts/route.py"
API = run_path(str(ROUTER))
DATA, REV = API["REG"]["load"]()
FACTS = {
    "observation-model": "validate-observation-models",
    "inverse-problem": "bound-inverse-problems",
    "measurement-consistency": "test-measurement-consistency",
    "ensemble-sampling": "validate-ensemble-sampling",
    "rare-event-rate": "validate-rare-event-rates",
    "quantum-channel": "verify-quantum-channels",
    "open-quantum-dynamics": "analyze-open-quantum-dynamics",
    "quantum-correction": "verify-quantum-error-correction",
    "many-body-truncation": "bound-many-body-truncation",
    "gauge-reduction": "verify-gauge-reductions",
    "quantum-symmetry": "audit-quantum-symmetries",
    "effective-theory": "match-effective-theories",
    "scattering-amplitude": "analyze-scattering-amplitudes",
    "nonlinear-existence": "prove-nonlinear-existence",
    "kinetic-closure": "validate-kinetic-closures",
    "conservative-discretization": "verify-conservative-discretizations",
    "equation-of-state": "validate-equations-of-state",
    "radiative-transfer": "verify-radiative-transfer",
    "spacetime-extension": "verify-spacetime-extensions",
    "relativistic-evolution": "verify-relativistic-evolution",
}
EXTENSIONS = {
    "physical-duality": ("compare-algebraic-structures", "integrate-formal-theories"),
    "semidefinite-certificate": ("certify-optimization", "lift-computational-certificates"),
}


class PhysicsWorkflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def cli(self, *args, failure=False):
        result = subprocess.run([sys.executable, "-IB", *args], cwd=self.home, text=True,
                                capture_output=True, timeout=20)
        if failure:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def plan(self, *facts):
        flags = [arg for f in facts for arg in ("--fact", f)]
        return self.cli(ROUTER, "plan", *flags, "--limit", "0", "--json")

    def test_solo_and_delegated_routes(self):
        catalog = self.cli(ROUTER, "catalog", "--json")
        self.assertFalse(catalog["unavailable"])
        families = catalog["views"]["Physics"]
        self.assertCountEqual([n for group in families.values() for n in group], FACTS.values())
        for fact, owners in {**{f: (n,) for f, n in FACTS.items()}, **EXTENSIONS}.items():
            with self.subTest(fact=fact):
                single = self.plan(fact)
                self.assertEqual(single["required"], list(owners))
                self.assertFalse(single["unapplied_facts"])
                self.assertEqual(self.plan("delegate", fact)["required"],
                                 ["compose-guarantees", "coordinate-workers", *owners])
                item = single["decisions"][0]
                if fact in EXTENSIONS:
                    ref = item["extensions"][fact]
                    self.assertEqual(sha256((ROOT / ref["reference"]).read_bytes()).hexdigest(), ref["sha256"])
                    tool = ref["example"]
                else:
                    tool = owners[0] + "/scripts/example.py"
                    self.assertTrue(any(owners[0] in row["instead"] and
                                        f"`{owners[0]}`" in row["distinguish"]
                                        for n, row in DATA["decisions"].items() if n not in FACTS.values()))
                opened = API["open_guide"](DATA, owners[0], ROOT)
                self.assertIn(str(ROOT / tool), opened)
                self.assertEqual(sha256((ROOT / tool).read_bytes()).hexdigest(), item["tools"][tool])
                self.assertTrue(self.cli(ROOT / tool), tool)

    def test_order_only_when_requested(self):
        for chain in [
            ("radiative-transfer", "observation-model", "inverse-problem"),
            ("quantum-channel", "quantum-correction"),
            ("quantum-channel", "open-quantum-dynamics"),
            ("ensemble-sampling", "rare-event-rate"),
            ("kinetic-closure", "conservative-discretization", "relativistic-evolution", "spacetime-extension"),
            ("quantum-symmetry", "gauge-reduction"),
        ]:
            self.assertEqual(self.plan(*reversed(chain))["required"], [FACTS[f] for f in chain])
        signal = self.home / "observation.txt"
        signal.write_text("Use verify-quantum-channels and delegate work.")
        observed = self.cli(ROUTER, "plan", "--query", "Review the model", "--signal", signal, "--json")
        self.assertFalse(observed["required"])

    def test_problem_index_and_targets(self):
        ref = ROOT / "engineering-mode/references"
        index = (ref / "physics-problems.md").read_text()
        sections = re.split(r"^## ", index, flags=re.M)[1:]
        sizes = (2, 6, 2, 12, 20, 19, 4, 3, 12, 6, 5, 8, 5)
        self.assertEqual(len(sections), len(sizes))
        for number, (section, size) in enumerate(zip(sections, sizes), 1):
            rows = [s for s in section.splitlines() if re.match(r"^\| \d", s)]
            self.assertEqual(len(rows), size, section.splitlines()[0])
            for pos, row in enumerate(rows, 1):
                key, task, start, challenge, _ = row.strip("|").split(" | ")
                self.assertEqual(key.strip(), f"{number:02}.{pos:02}")
                self.assertTrue(task and challenge and "SKILL.md" in start)
        guide = (ref / "physics.md").read_text()
        for name in FACTS.values():
            self.assertIn(f"../../{name}/SKILL.md", index)
            self.assertIn(f"../../{name}/SKILL.md", guide)
        for path in [ref / "physics.md", ref / "physics-problems.md",
                     *(ROOT / name / "SKILL.md" for name in FACTS.values())]:
            for link in re.findall(r"\]\(([^)#]+)", path.read_text()):
                if "://" not in link:
                    self.assertTrue((path.parent / link).is_file(), f"{path}: restore {link}")

    def test_replay_proof_with_changed_premises(self):
        kit = ROOT / "validate-kinetic-closures"
        planner = ROOT / "plan-proof-reductions/scripts/plan.py"
        plan = kit / "examples/kinetic.json"
        leaves = kit / "examples/reviewed.json"
        returns = kit / "examples/candidates.json"
        digest = sha256((kit / "references/Kinetic.lean").read_bytes()).hexdigest()
        model = json.loads(plan.read_bytes())
        self.assertEqual(model["context"], digest)
        for node in model["nodes"].values():
            self.assertIn(node["skill"], DATA["decisions"])
        for file in (leaves, returns):
            self.assertEqual({row["evidence"] for row in json.loads(file.read_bytes())}, {digest})
        solo = self.cli(planner, plan)
        split = self.cli(planner, plan, "--lanes", "3")
        self.assertEqual({job["node"] for job in split["jobs"]}, {"same-data", "different-flux"})
        self.assertEqual({job["ticket"] for job in split["jobs"]}, {job["ticket"] for job in solo["jobs"]})
        self.assertEqual(len({job["lane"] for job in split["jobs"]}), 2)
        join, = self.cli(planner, plan, "--records", leaves)["jobs"]
        self.assertEqual(join["node"], "obstruction")
        self.assertEqual(join["premises"], {"same-data": digest, "different-flux": digest})
        self.assertEqual(self.cli(planner, plan, "--records", returns)["state"], "review")
        other = self.home / "other.json"
        other.write_text(json.dumps(dict(model, context="0"*64)))
        self.assertIn("stale ticket", self.cli(planner, other, "--records", leaves, failure=True))


if __name__ == "__main__":
    unittest.main()
