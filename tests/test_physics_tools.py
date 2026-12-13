"""Exercise the six linked tools through public interfaces in a checkout or installation."""

import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
TOOLS = {
    "match": "calibrate-lattice-models",
    "fermions": "audit-fermion-algebra",
    "reflection": "check-field-reconstruction",
    "subsystems": "identify-quantum-subsystems",
}


class PhysicsTools(unittest.TestCase):
    def launch(self, name, command, payload=None, code=0):
        p = subprocess.run([sys.executable, "-IB", SKILLS / name / "scripts" / command[0], *command[1:]],
                           input=payload, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, code, (p.stderr, p.stdout))
        if code:
            self.assertFalse(p.stdout)
            self.assertIn(b"example.json", p.stderr)
            self.assertNotIn(b"Traceback", p.stderr)
            return
        return json.loads(p.stdout)

    def test_documented_examples_and_input_recovery(self):
        results = {}
        for tool, name in TOOLS.items():
            with self.subTest(tool=tool):
                path = SKILLS / name / "examples/example.json"
                file = tool + ".py"
                answer = self.launch(name, [file, path])
                self.assertEqual(answer["input_sha256"], sha256(path.read_bytes()).hexdigest())
                self.launch(name, [file, "-"], b'{"left": 0, "left": 1}', 2)
                self.assertEqual(self.launch(name, [file, "-"], path.read_bytes()), answer)
                results[tool] = answer
        self.assertEqual(results["match"]["result"], "excluded")
        self.assertEqual(results["match"]["flow"]["bounds"], ["1/100", "3/100"])
        self.assertEqual(results["fermions"]["result"]["action"], [[6, 3, "-1"], [3, 6, "-1"]])
        self.assertEqual(results["subsystems"]["result"]["factor_dimensions"], [2, 2])
        witness = results["reflection"]
        x, y = map(Fraction, witness["witness"])
        q = x*x + Fraction(3, 2)*x*y + Fraction(1, 2)*y*y
        self.assertLess(q, 0)
        self.assertEqual(q, Fraction(witness["quadratic_form"]))

    def test_one_link(self):
        report = self.launch(TOOLS["match"], ["one_link.py"])
        self.assertEqual(report["scope"], "fixed_two_site_model_with_energy_rescaling")
        self.assertEqual(report["states"], [[1, 1], [2, -1]])
        self.assertEqual(report["undressed_transitions_leaving_sector"], 2)
        # In the selected sector the physical Hamiltonian equals 2 |v><v| with v = (1,-2).
        self.assertEqual(report["generator"], [[2*x*y for y in (1, -2)] for x in (1, -2)])
        self.assertFalse(report["tensor_factors"])
        self.assertEqual(report["joint_center"], 2)
        self.assertEqual(report["matched"], ["run2", "run4", "run8"])
        self.assertEqual(report["checks"]["weight"], ["inside"] * 3)
        variance = 1 - Fraction(4-1, 5)**2
        self.assertEqual(Fraction(report["weight"]), variance)
        self.assertEqual(report["samples"], {str(i): str(variance / 2**i) for i in range(2, 7)})
        self.assertEqual((report["reflection"], report["rank"]), ("positive_semidefinite", 1))
        self.assertEqual(report["inverse_bound_given_exact_identity"], "sufficient")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=Path, default=SKILLS, help="Installed skills directory")
    args = parser.parse_args()
    SKILLS = args.skills
    unittest.main(argv=[sys.argv[0]])
