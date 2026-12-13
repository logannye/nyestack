"""Check the two public CLIs together, including a caller's choice of vacuum."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
SPECTRUM = "analyze-quantum-spectra/scripts/spectrum.py"
BOUNDS = "prove-uniform-bounds/scripts/bounds.py"


class WeightTests(unittest.TestCase):
    def run_cli(self, script, data=None):
        if data is None:
            path = SKILLS / script.split("/")[0] / "examples" / "example.json"
            source, raw = str(path), None
        else:
            source, raw = "-", json.dumps(data)
        call = subprocess.run([sys.executable, "-IB", SKILLS / script, source], input=raw,
                              text=True, capture_output=True, timeout=15)
        self.assertEqual(call.returncode, 0, call.stderr)
        return json.loads(call.stdout)

    def test_two_first_examples(self):
        rates = self.run_cli(BOUNDS)
        self.assertEqual(rates["result"], "inconclusive")
        self.assertEqual(rates["shortfall"], ["4", "0"])
        self.assertEqual(rates["first_obstruction"]["id"], "U")
        probe = self.run_cli(SPECTRUM)
        self.assertEqual(probe["scope"], "finite-matrix")
        self.assertEqual(probe["low_band"]["multiplicity"], 1)
        self.assertEqual(probe["low_band"]["visible_levels"], 0)
        self.assertEqual(probe["low_band"]["weight"]["upper"], "0")
        self.assertEqual(probe["shifted_resolvent"], "1/4")

    def test_project_then_bound_the_reciprocal(self):
        page = SKILLS / "engineering-mode/references/spectral-weight.md"
        samples = re.findall(r"python3 -IB skills/(\S+) - <<'JSON'\n(.*?)\nJSON\n",
                             page.read_text(encoding="utf-8"), re.S)
        self.assertEqual([name for name, _ in samples], [SPECTRUM, BOUNDS],
                         f"Keep both runnable standard-input examples in {page}")
        probe, proof = [json.loads(text) for _, text in samples]
        member = self.run_cli(SPECTRUM, probe)
        self.assertEqual(member["remaining_weight"], "10/9")
        self.assertEqual(member["shifted_resolvent"], "11/36")
        self.assertEqual(member["low_band"]["fraction"]["lower"], "1/10")
        self.assertEqual(self.run_cli(BOUNDS, proof)["result"], "refuted")

        # These finite projections test the formulas. The derivation for all n is in the guide.
        for n in (1, 3, 257):
            for a, b in ((f"1/{n}", 1), (1, f"1/{n}")):
                with self.subTest(n=n, a=a):
                    result = self.run_cli(SPECTRUM, dict(probe, vector=[4, a, b]))
                    low = result["low_band"]
                    self.assertEqual(result["removed_weight"], "16")
                    self.assertEqual((low["multiplicity"], low["visible_levels"]), (1, 1))
                    numerator = Fraction(a)**2
                    fraction = numerator / (numerator + Fraction(b)**2)
                    for end in ("lower", "upper"):
                        self.assertEqual(Fraction(low["weight"][end]), numerator)
                        self.assertEqual(Fraction(low["fraction"][end]), fraction)

        low_step = next(step for step in proof["steps"] if step["id"] == "L")
        low_step.update(lower=[0, 0], upper=[0, 0])
        self.assertEqual(self.run_cli(BOUNDS, proof)["result"], "sufficient")
        low_step["family"] = "other-sector"
        self.assertEqual(self.run_cli(BOUNDS, proof)["result"], "inconclusive")

    def test_vacuum_choice_survives_degeneracy(self):
        probe = {"hamiltonian": [[0, 0, 0], [0, 0, 0], [0, 0, 3]],
                 "vector": [4, 1, 1], "cutoff": 1, "shift": 1}
        for request, weight in [(probe, 0), (dict(probe, vacuum=[1, 0, 0]), 1)]:
            result = self.run_cli(SPECTRUM, request)
            self.assertEqual(result["vacuum_multiplicity"], 2)
            self.assertEqual(Fraction(result["removed_weight"]), 17 - weight)
            self.assertEqual(Fraction(result["shifted_resolvent"]), Fraction(1, 4) + weight)
            for end in ("lower", "upper"):
                self.assertEqual(Fraction(result["low_band"]["weight"][end]), weight)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=Path, default=SKILLS, help="Installed skills directory")
    args = parser.parse_args()
    SKILLS = args.skills
    unittest.main(argv=[sys.argv[0]])
