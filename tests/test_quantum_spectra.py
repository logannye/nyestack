"""Drive the spectral CLI against explicit eigenvectors and algebraic inequalities."""

from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/analyze-quantum-spectra"
BASE = dict(hamiltonian=[[0]], vector=[1], cutoff=0, shift=1)


def interval(value):
    return {"lower": str(value), "upper": str(value)}


def bounds(box):
    return F(box["lower"]), F(box["upper"])


class SpectraTests(unittest.TestCase):
    def invoke(self, data, *, error=None, path="-"):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        run = subprocess.run([sys.executable, "-IB", "scripts/spectrum.py", path], cwd=SKILL,
                             input=raw if path == "-" else b"", capture_output=True, timeout=15)
        if error:
            self.assertEqual(run.returncode, 2, run)
            self.assertEqual(run.stdout, b"")
            self.assertIn(error, run.stderr.decode())
            self.assertIn(b"rerun", run.stderr)
            self.assertNotIn(b"Traceback", run.stderr)
            return
        self.assertEqual(run.returncode, 0, run)
        self.assertEqual(run.stderr, b"")
        result = json.loads(run.stdout)
        self.assertEqual(result["scope"], "finite-matrix")
        self.assertEqual(result["input_sha256"], hashlib.sha256(raw).hexdigest())
        return result

    def test_dark_and_visible(self):
        for example, seen in [("example", 0), ("visible", 1)]:
            path = f"examples/{example}.json"
            raw = (SKILL / path).read_bytes()
            result = self.invoke(raw, path=path)
            self.assertEqual(result, self.invoke(raw))
            band = result["low_band"]
            self.assertEqual(band["multiplicity"], 1)
            self.assertEqual(band["at_cutoff"], 1)
            self.assertEqual(band["at_cutoff_weight"], str(seen))
            self.assertEqual(band["visible_levels"], seen)
            self.assertEqual(band["weight"], interval(seen))
            self.assertEqual(band["fraction"], interval(F(seen, 2)))
            self.assertEqual(result["rayleigh"], str(3 - seen))
            self.assertEqual(result["shifted_resolvent"], str(F(1 + 2 * seen, 4)))

    def test_rational_rotation(self):
        # Eigenvectors (3,4)/5 and (-4,3)/5 at energies 1 and 3.
        for x, y in [(0, 2), (-3, -1), (1, 0), (0, 0)]:
            data = dict(hamiltonian=[["57/25", "-24/25"], ["-24/25", "43/25"]],
                        vector=[str(F(3*x-4*y, 5)), str(F(4*x+3*y, 5))], cutoff=2, shift="1/2")
            report = self.invoke(data)
            self.assertEqual(report["low_band"]["weight"], interval(x*x))
            self.assertEqual(report["low_band"]["visible_levels"], int(x != 0))
            self.assertEqual(report["remaining_weight"], str(x*x+y*y))
            self.assertEqual(report["shifted_resolvent"], str(F(2*x*x, 3)+F(2*y*y, 7)))
            self.assertEqual(report["vacuum_multiplicity"], 0)

    def test_complex_projector_keeps_other_zero_modes(self):
        # The zero space is spanned by (-i,1,0) and (0,0,1).
        data = dict(hamiltonian=[[1, [0, 1], 0], [[0, -1], 1, 0], [0, 0, 0]],
                    vector=[1, [0, "-1/2"], [0, 2]], cutoff=0, shift=2)
        full = self.invoke(data)
        self.assertEqual(full["vacuum_multiplicity"], 2)
        self.assertEqual(full["removed_weight"], "33/8")
        self.assertEqual(full["remaining_weight"], "9/8")
        self.assertEqual(full["low_band"]["multiplicity"], 0)
        self.assertEqual(full["shifted_resolvent"], "9/32")
        one = self.invoke(dict(data, vacuum=[[0, -2], 2, 0]))
        self.assertEqual(one["vacuum_policy"], "rank-one")
        self.assertEqual(one["removed_weight"], "1/8")
        self.assertEqual(one["remaining_weight"], "41/8")
        band = one["low_band"]
        self.assertEqual(band["multiplicity"], 1)
        self.assertEqual(band["at_cutoff"], 1)
        self.assertEqual(band["visible_levels"], 1)
        self.assertEqual(band["weight"], interval(4))
        self.assertEqual(band["fraction"], interval("32/41"))
        self.assertEqual(one["rayleigh"], "18/41")
        self.assertEqual(one["shifted_resolvent"], "73/32")

    def test_no_retained_vector(self):
        for value in [0, 3]:
            result = self.invoke(dict(BASE, vector=[value]))
            self.assertEqual(result["remaining_weight"], "0")
            self.assertEqual(result["low_band"]["weight"], interval(0))
            self.assertIsNone(result["low_band"]["fraction"])
            self.assertIsNone(result["rayleigh"])
            self.assertEqual(result["shifted_resolvent"], "0")

    def test_exact_cutoff_and_repeated_level(self):
        data = dict(ground_energy=-2, hamiltonian=[[-2, 0, 0], [0, "-5/3", 0], [0, 0, "-5/3"]],
                    vector=[2, 1, 2], shift="2/3", bits=1)
        for cutoff, count, edge in [("33333333/100000000", 0, 0), ("1/3", 2, 2),
                                    ("33333334/100000000", 2, 0)]:
            report = self.invoke(dict(data, cutoff=cutoff))
            item = report["eigenvalue_intervals"][1]
            self.assertEqual(item, dict(lower="1/3", upper="1/3", kind="point",
                                        multiplicity=2, distinct_levels=1))
            band = report["low_band"]
            self.assertEqual(band["multiplicity"], count)
            self.assertEqual(band["at_cutoff"], edge)
            self.assertEqual(band["visible_levels"], int(bool(count)))
            self.assertEqual(band["weight"], interval(5 if count else 0))
            self.assertEqual(report["shifted_resolvent"], "5")

    def test_irrational_level_and_residue(self):
        # Scaled gaps 10^6 (lambda - 1) obey z²-z-1=0. Low weight is (1+1/sqrt(5))/2.
        data = dict(hamiltonian=[[1, "1/1000000"], ["1/1000000", "1000001/1000000"]],
                    vector=[1, 0], cutoff=1, shift=1, bits=48)
        report = self.invoke(data)
        self.assertEqual(len(report["eigenvalue_intervals"]), 2)
        for i, item in enumerate(report["eigenvalue_intervals"]):
            self.assertEqual(item["kind"], "open")
            lo, hi = bounds(item)
            a, b = (lo-1)*10**6, (hi-1)*10**6
            self.assertLessEqual(hi-lo, F(1, 2**48))
            self.assertLess((a*a-a-1)*(b*b-b-1), 0)
            self.assertEqual(i, int(lo > 1))
        low = report["low_band"]
        self.assertTrue(low["fraction_precision_met"])
        self.assertEqual((low["multiplicity"], low["visible_levels"]), (1, 1))
        a, b = bounds(low["weight"])
        self.assertGreater(a, F(1, 2))
        self.assertLessEqual(5*(2*a-1)**2, 1)
        self.assertGreaterEqual(5*(2*b-1)**2, 1)
        self.assertLessEqual(b-a, F(1, 2**48))

    def test_open_bin_next_to_exact_point(self):
        h = [[1, 1, 0, 0, 0], [1, 10000000, 0, 0, 0], [0, 0, 1, 1, 0],
             [0, 0, 1, 10000001, 0], [0, 0, 0, 0, 1]]
        result = self.invoke(dict(hamiltonian=h, vector=[0, 0, 0, 0, 1], cutoff=1, shift=1, bits=1))
        cluster, point = result["eigenvalue_intervals"][:2]
        self.assertEqual(cluster, dict(lower="1/2", upper="1", kind="open",
                                       multiplicity=2, distinct_levels=2))
        self.assertEqual(point["kind"], "point")
        self.assertEqual(result["low_band"]["multiplicity"], 3)
        self.assertEqual(result["low_band"]["visible_levels"], 1)

    def test_close_pair_reports_unresolved_precision(self):
        diagonal = [1] + [999999999]*6 + [1]
        h = [[diagonal[i] if i == j else "1/999999999" if abs(i-j) == 1 else 0
              for i in range(8)] for j in range(8)]
        low = self.invoke(dict(hamiltonian=h, vector=[1]+[0]*7, cutoff=1, shift=1))["low_band"]
        self.assertEqual((low["multiplicity"], low["visible_levels"]), (2, 2))
        self.assertFalse(low["fraction_precision_met"])
        self.assertEqual(bounds(low["fraction"]), (0, 1))

    def test_reject_bad_inputs_and_recover(self):
        for key, value in [
            ("hamiltonian", [[1, 0], [1, 1]]), ("hamiltonian", [[[0, 1]]]),
            ("hamiltonian", [[-1]]), ("hamiltonian", [[]]),
            ("hamiltonian", [[0]*9]*9), ("hamiltonian", [[False]]),
            ("vector", []), ("vector", [[1]]), ("vector", ["1/0"]),
            ("vacuum", [0]), ("shift", 0), ("shift", 1.0), ("shift", -1),
            ("cutoff", -1), ("cutoff", float("nan")), ("shift", float("inf")),
            ("bits", True), ("bits", 65), ("ground_energy", True), ("typo", 3)
        ]:
            with self.subTest(key=key, value=value):
                self.invoke({**BASE, key: value}, error=key)
        self.invoke(dict(BASE, hamiltonian=[[1]], vacuum=[1]), error="vacuum")
        self.invoke(b'{"shift": 0, "shift": 1}', error="duplicate")
        self.invoke(b" " * 65537, error="exceeds")
        self.invoke(b"[]", error="input")
        self.invoke(b"{", error="line 1")
        self.invoke(b"\xff", error="utf-8")
        self.invoke(dict(BASE, cutoff="1/3"))


if __name__ == "__main__":
    unittest.main()
