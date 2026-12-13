"""Check the standalone subsystem tool against matrix units and a binary Pauli oracle."""

import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/identify-quantum-subsystems"
EXAMPLE = "examples/example.json"
X = [[0, 1], [1, 0]]
Z = [[1, 0], [0, -1]]


def tensor(a, b):
    return [[x*y for x in row for y in other] for row in a for other in b]


def pauli(mask):
    """The low two bits flip qubits and the high two bits contribute signs."""
    flip, sign = mask & 3, mask >> 2
    imaginary = (flip & sign).bit_count() % 2
    rows = [[0] * 4 for _ in range(4)]
    for col in range(4):
        value = (-1)**((sign & col).bit_count())
        rows[col ^ flip][col] = [0, value] if imaginary else value
    return rows


def commute(a, b):
    return ((a & (b >> 2)) ^ (b & (a >> 2))).bit_count() % 2 == 0


def counts(masks):
    products = {0}
    for mask in masks:
        products |= {x ^ mask for x in products}
    compatible = {p for p in range(16) if all(commute(p, m) for m in masks)}
    return dict(algebra=len(products), commutant=len(compatible), center=len(products & compatible))


class SubsystemsTests(unittest.TestCase):
    def invoke(self, data, *, path="-", error=None):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        run = subprocess.run([sys.executable, "-IB", "scripts/subsystems.py", path], cwd=SKILL,
                             input=raw if path == "-" else b"", timeout=15, capture_output=True)
        if error:
            self.assertEqual(run.returncode, 2, run)
            self.assertEqual(run.stdout, b"")
            self.assertIn(error, run.stderr.decode())
            self.assertIn(b"rerun", run.stderr)
            self.assertNotIn(b"Traceback", run.stderr)
            return
        self.assertEqual(run.returncode, 0, run)
        self.assertEqual(run.stderr, b"")
        report = json.loads(run.stdout)
        self.assertEqual(report["scope"], "finite-observable-algebras")
        self.assertEqual(report["input_sha256"], hashlib.sha256(raw).hexdigest())
        return report["result"]

    def test_two_qubits_and_cnot_conjugation(self):
        raw = (SKILL / EXAMPLE).read_bytes()
        report = self.invoke(raw, path=EXAMPLE)
        self.assertEqual(report, self.invoke(raw))
        self.assertTrue(report["tensor_factors"])
        self.assertEqual(report["factor_dimensions"], [2, 2])
        self.assertEqual(report["dimension"], 4)
        self.assertEqual(report["left"], dict(algebra=4, commutant=4, center=1))
        self.assertEqual(report["right"], report["left"])
        self.assertEqual(report["joint"], dict(algebra=16, commutant=1, center=1))
        data = json.loads(raw)
        order = (0, 1, 3, 2)
        for side, matrices in data.items():
            data[side] = [[[m[i][j] for j in order] for i in order] for m in matrices]
        self.assertEqual(data["left"][0], tensor(X, X))
        self.assertEqual(report, self.invoke(data))

    def test_pauli_products_orthogonal_up_to_phase(self):
        families = [(0,), (1,), (1, 2), (1, 4), (2, 8), (3, 5), (5, 10, 15), (1, 2, 4, 8)]
        for a, b in itertools.product(families, repeat=2):
            with self.subTest(left=a, right=b):
                report = self.invoke(dict(left=list(map(pauli, a)), right=list(map(pauli, b))))
                for side, masks in (("left", a), ("right", b), ("joint", a+b)):
                    self.assertEqual(report[side], counts(masks))
                together = all(commute(x, y) for x in a for y in b)
                complete = counts(a+b)["algebra"] == 16
                self.assertEqual(report["commute"], together)
                self.assertEqual(report["witness"] is None, together)
                self.assertEqual(report["full_generation"], complete)
                self.assertEqual(report["tensor_factors"], together and complete and a != (0,) and b != (0,))

    def test_unequal_factors_at_size_limit(self):
        eye2 = [[1, 0], [0, 1]]
        eye3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        # Distinct diagonal entries give the three vertex projections. The path gives all matrix units.
        path = [[0, 1, 0], [1, 0, 1], [0, 1, 0]]
        diag = [[1, 0, 0], [0, 2, 0], [0, 0, 3]]
        left = [tensor(g, eye3) for g in (X, Z)] * 4
        right = [tensor(eye2, g) for g in (path, diag)] * 4
        result = self.invoke(dict(left=left, right=right))
        self.assertTrue(result["tensor_factors"])
        self.assertEqual(result["factor_dimensions"], [2, 3])
        self.assertEqual(result["right"], dict(algebra=9, commutant=4, center=1))

    def test_central_projection_and_degeneracy(self):
        proj = [[1, 0, 0], [0, 1, 0], [0, 0, 0]]
        flip = [[0, 1, 0], [1, 0, 0], [0, 0, 0]]
        diag = [[1, 0, 0], [0, -1, 0], [0, 0, 0]]
        report = self.invoke(dict(left=[flip, diag], right=[proj]))
        self.assertTrue(report["commute"])
        self.assertFalse(report["tensor_factors"])
        self.assertIsNone(report["factor_dimensions"])
        self.assertEqual(report["joint"], dict(algebra=5, commutant=2, center=2))
        self.assertEqual(report["right"], dict(algebra=2, commutant=5, center=2))

    def test_scalar_side(self):
        for left, right, sizes in [([[[0]]], [[[1]]], [1, 1]), ([X, Z], [[[0, 0], [0, 0]]], [2, 1])]:
            report = self.invoke(dict(left=left, right=right))
            self.assertTrue(report["full_generation"])
            self.assertEqual(report["factor_dimensions"], sizes)
            self.assertFalse(report["tensor_factors"])

    def test_tiny_commutator_has_original_units(self):
        tiny = [[0, [0, "1/999999999"]], [[0, "-1/999999999"], 0]]
        diag = [["1/999999999", 0], [0, 0]]
        result = self.invoke(dict(left=[diag, tiny], right=[diag]))
        self.assertFalse(result["tensor_factors"])
        self.assertTrue(result["full_generation"])
        self.assertEqual(result["witness"], dict(left=1, right=0, row=0, column=1,
                                                value=["0", f"-1/{999999999**2}"]))
        diag[1][1] = diag[0][0]
        self.assertIsNone(self.invoke(dict(left=[diag, tiny], right=[diag]))["witness"])

    def test_strict_json_and_bounds(self):
        for bad in (True, 1.0, None, float("nan"), float("-inf"), "1/0", "+1", "1e1", 10**9, [1]):
            self.invoke(dict(left=[[[0]]], right=[[[bad]]]), error="right[0][0][0]")
        for bad, hint in [(b'{"left":[],"left":[]}', "duplicate"), (b"\xff", "utf-8"),
                          (b" " * 65537, "65536"), (b"{", "line 1"),
                          (dict(left=[X], right=[X], extra=1), "exactly"),
                          (dict(left=[X], right=[]), "right"), (dict(left=[X]*9, right=[X]), "left"),
                          (dict(left=[X * 4], right=[X]), "left[0]"),
                          (dict(left=[X], right=[[[0]]]), "right[0]"),
                          (dict(left=[X], right=[[[1], [0, 1]]]), "right[0][0]"),
                          (dict(left=[X], right=[[[1, 0], [2, 1]]]), "Hermiticity"),
                          (dict(left=[[[[0, 1]]]], right=[[[0]]]), "Hermiticity"),
                          (dict(left=[[["1/65537", 0], [0, "1/65539"]]], right=[Z]), "common denominator")]:
            self.invoke(bad, error=hint)
        self.invoke(dict(left=[[[999999999]]], right=[[["-999999999"]]]))


if __name__ == "__main__":
    unittest.main()
