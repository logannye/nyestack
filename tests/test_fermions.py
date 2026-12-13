"""Observe the public CLI against Fock identities and an independent tensor product."""

from fractions import Fraction
import hashlib
from itertools import combinations_with_replacement
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/audit-fermion-algebra"


def term(*word, c=1):
    return {"coefficient": c, "word": list(word)}


def kron(a, b):
    return [[x * y for x in row for y in other] for row in a for other in b]


def multiply(a, b):
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def tensor_reference(modes, terms):
    """Left-to-right multiplication of dense Jordan-Wigner matrices, mode 0 last."""
    identity = [[1, 0], [0, 1]]
    parity = [[1, 0], [0, -1]]
    local = {"+": [[0, 0], [1, 0]], "-": [[0, 1], [0, 0]]}
    size = 2**modes
    total = [[0] * size for _ in range(size)]
    for item in terms:
        weight = Fraction(item["coefficient"])
        product = [[int(i == j) for j in range(size)] for i in range(size)]
        for symbol, index in item["word"]:
            matrix = [[1]]
            for j in range(modes - 1, -1, -1):
                if j == int(index):
                    block = local[symbol]
                else:
                    block = parity if j < int(index) else identity
                matrix = kron(matrix, block)
            product = multiply(product, matrix)
        for row in range(size):
            for col in range(size):
                total[row][col] += weight * product[row][col]
    return [[r, c, str(total[r][c])] for c in range(size) for r in range(size) if total[r][c]]


class FermionsTests(unittest.TestCase):
    def invoke(self, data, *, path="-", error=None):
        raw = data if type(data) is bytes else json.dumps(data).encode()
        run = subprocess.run([sys.executable, "-IB", "scripts/fermions.py", path],
                             cwd=SKILL, input=raw if path == "-" else b"",
                             capture_output=True, timeout=15)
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
        self.assertEqual(report["scope"], "finite-spinless-fock")
        self.assertEqual(report["input_sha256"], hashlib.sha256(raw).hexdigest())
        request = json.loads(raw)
        self.assertEqual(report["modes"], request["modes"])
        self.assertEqual(report["particles"], request.get("particles"))
        return report["result"]

    def test_nonadjacent_hop(self):
        path = "examples/example.json"
        raw = (SKILL / path).read_bytes()
        result = self.invoke(raw, path=path)
        self.assertEqual(result, self.invoke(raw))
        self.assertEqual(result["sector"], [3, 5, 6])
        self.assertEqual(result["action"], [[6, 3, "-1"], [3, 6, "-1"]])
        self.assertTrue(result["hermitian"])
        self.assertIsNone(result["hermitian_witness"])
        self.assertTrue(result["conserves_number"])
        self.assertIsNone(result["number_witness"])
        self.assertTrue(result["preserves_sector"])
        self.assertEqual(result["leakage"], [])
        empty_middle = dict(json.loads(raw), particles=1)
        self.assertEqual(self.invoke(empty_middle)["action"], [[4, 1, "1"], [1, 4, "1"]])

    def test_swap_mode_labels(self):
        forward = self.invoke(dict(modes=2, terms=[term("+0", "+1")]))
        swapped = self.invoke(dict(modes=2, terms=[term("+1", "+0")]))
        self.assertEqual(forward["action"], [[3, 0, "1"]])
        self.assertEqual(swapped["action"], [[3, 0, "-1"]])

    def test_products_can_leave_then_return(self):
        hop = [term("+0", "-1"), term("+1", "-0")]
        selected = dict(modes=2, particles=1)
        result = self.invoke(dict(selected, terms=hop))
        self.assertEqual(result["sector"], [1, 2])
        self.assertEqual(result["action"], [[2, 1, "1"], [1, 2, "1"]])
        for token in ("+0", "-1", "+1", "-0"):
            factor = self.invoke(dict(selected, terms=[term(token)], compare=[]))
            self.assertFalse(factor["preserves_sector"])
            self.assertFalse(factor["equal_on_sector"])
            self.assertEqual(factor["leakage"], factor["action"])
            self.assertEqual(len(factor["action"]), 1)

    def test_all_three_mode_anticommutators(self):
        for a, b in combinations_with_replacement(("+0", "-0", "+1", "-1", "+2", "-2"), 2):
            with self.subTest(a=a, b=b):
                same_mode_mixed = a[1] == b[1] and a[0] != b[0]
                terms = [term(a, b), term(b, a)]
                rhs = [term()] if same_mode_mixed else []
                result = self.invoke(dict(modes=3, terms=terms, compare=rhs))
                expected = [[i, i, "1"] for i in range(8)] if same_mode_mixed else []
                self.assertEqual(result["action"], expected)
                self.assertTrue(result["equal_on_sector"])
                self.assertIsNone(result["comparison_witness"])

    def test_dense_reference_and_adjoint(self):
        terms = [
            term(c="-1/3"), term("+2", "-0", c=2), term("+1", c="-7/4"),
            term("+1", "+0", "-2", c="2/5"), term("-2", "+2", "+0"),
            term("+1", "-1", "+0", "-0", c=-5), term("-0", "+1", "-1"),
        ]
        expected = tensor_reference(3, terms)
        result = self.invoke(dict(modes=3, terms=terms))
        self.assertEqual(result["action"], expected)
        self.assertTrue(result["preserves_sector"])
        self.assertFalse(result["conserves_number"])
        self.assertFalse(result["hermitian"])
        transposed = [term(*(("-" if s == "+" else "+") + j for s, j in reversed(t["word"])),
                           c=t["coefficient"]) for t in terms]
        adjoint = self.invoke(dict(modes=3, terms=transposed))
        transpose = sorted([[c, r, v] for r, c, v in expected], key=lambda e: (e[1], e[0]))
        self.assertEqual(adjoint["action"], transpose)
        self.assertTrue(self.invoke(dict(modes=3, terms=terms + transposed))["hermitian"])

    def test_global_checks_see_an_incoming_transition(self):
        data = dict(modes=1, particles=0, terms=[term("-0")], compare=[])
        result = self.invoke(data)
        self.assertTrue(result["preserves_sector"])
        self.assertTrue(result["equal_on_sector"])
        self.assertFalse(result["conserves_number"])
        self.assertEqual(result["number_witness"], [0, 1, "1"])
        self.assertFalse(result["hermitian"])
        self.assertEqual(result["hermitian_witness"], dict(source=0, target=1, left="0", right="1"))
        other = self.invoke(dict(data, particles=1))
        self.assertEqual(other["leakage"], [[0, 1, "1"]])
        self.assertFalse(other["equal_on_sector"])
        self.assertEqual(other["comparison_witness"], dict(source=1, target=0, left="1", right="0"))
        reverse = self.invoke(dict(data, terms=[], compare=[term("+0")]))
        self.assertFalse(reverse["equal_on_sector"])
        self.assertEqual(reverse["comparison_witness"], dict(source=0, target=1, left="0", right="1"))

    def test_cancellation_before_sector_check(self):
        terms = [term("+0", c="1/3"), term("+0", c="-2/6"), term("-0", c=0)]
        data = dict(modes=1, terms=terms, particles=0, compare=[])
        result = self.invoke(data)
        self.assertEqual(result["leakage"], [])
        self.assertTrue(result["preserves_sector"])
        self.assertTrue(result["equal_on_sector"])
        extra = [term("+0", c=c) for c in (999999999, "1/999999999", -999999999)]
        for order in (extra, extra[::-1]):
            changed = self.invoke(dict(data, terms=terms + order))
            self.assertFalse(changed["equal_on_sector"])
            self.assertEqual(changed["leakage"], [[1, 0, "1/999999999"]])

    def test_limits_and_repeated_words(self):
        terms = [term(*(["+7", "-7"] * 16), c="999999999")] * 32
        result = self.invoke(dict(modes=8, terms=terms))
        self.assertEqual(result["sector"], list(range(256)))
        self.assertEqual(result["action"], [[i, i, str(999999999 * 32)] for i in range(128, 256)])
        valid = b'{"modes":1,"terms":[]}'
        self.assertEqual(self.invoke(valid.ljust(65536))["action"], [])
        self.invoke(valid.ljust(65537), error="65536")

    def test_reject_bad_input(self):
        cases = [
            (b'{"modes":1,"modes":2,"terms":[]}', "duplicate"),
            (b'{"modes":1,"terms":[{"coefficient":1,"word":[],"word":[]}]}', "duplicate"),
            (b'\xff', "utf-8"), (b'[', "line 1"), (b'[' * 3000, "examples/example.json"),
            (dict(modes=0, terms=[]), "modes"), (dict(modes=9, terms=[]), "modes"),
            (dict(modes=True, terms=[]), "modes"), (dict(modes=1, terms=[], particles=True), "particles"),
            (dict(modes=2, terms=[], particles=3), "particles"),
            (dict(modes=2, terms=[], particles=None), "particles"),
            (dict(modes=2, terms=[], compare=None), "compare"),
            (dict(modes=1, terms=[], particle=1), "particle"),
            (dict(modes=1, terms=[term()] * 33), "terms"),
            (dict(modes=1, terms=[term(*(["+0"] * 33))]), "terms[0].word"),
            (dict(modes=1, terms=[], compare=[term("-0", "+1")]), "compare[0].word[1]"),
        ]
        for data, message in cases:
            with self.subTest(message=message):
                self.invoke(data, error=message)
        for token in ("+00", "-1", 0, "+０", True):
            self.invoke(dict(modes=1, terms=[term(token)]), error="terms[0].word[0]")
        for value in (True, False, 0.5, float("nan"), float("inf"), "1/0", "1.0", 10**100):
            self.invoke(dict(modes=1, terms=[term(c=value)]), error="terms[0].coefficient")
        self.invoke(b"", path="examples/missing.json", error="missing.json")


if __name__ == "__main__":
    unittest.main()
