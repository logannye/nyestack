"""Check the public box certificate against hand calculations and explicit Jacobians."""
from fractions import Fraction
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import random
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/control-renormalization-flows"
EXAMPLE = SKILL / "examples/example.json"
TOOL = SKILL / "scripts/flow.py"


class Flow(unittest.TestCase):
    def invoke(self, doc=None, error=None):
        if doc is None:
            raw = EXAMPLE.read_bytes()
            args = [sys.executable, "-IB", "scripts/flow.py", "examples/example.json"]
        else:
            raw = doc if isinstance(doc, bytes) else json.dumps(doc).encode()
            args = [sys.executable, "-IB", TOOL, "-"]
        p = subprocess.run(args, cwd=SKILL, input=raw, capture_output=True, timeout=10)
        if error:
            self.assertEqual(p.returncode, 2, p)
            self.assertFalse(p.stdout)
            self.assertIn(error, p.stderr.decode())
            self.assertIn(b"examples/example.json", p.stderr)
            self.assertNotIn(b"Traceback", p.stderr)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(p.stderr)
        self.assertLess(len(p.stdout), 98304)
        answer = json.loads(p.stdout)
        self.assertEqual(answer["input_sha256"], sha256(raw).hexdigest())
        self.assertEqual(answer["scope"], "finite_polynomial_box")
        return answer

    def test_example_and_exact_replay(self):
        report = self.invoke()
        self.assertEqual(report, self.invoke(EXAMPLE.read_bytes()))
        self.assertEqual(report["result"], "certified")
        self.assertEqual(report["axes"], [{"image_bound": "5/16", "exact_margin": "3/16",
                                            "perturbed_margin": "5/32", "row_gain": "1/4"}])
        self.assertEqual(report["q"], "1/4")
        self.assertEqual(report["defect_norm"], "1/16")
        self.assertEqual(report["distance_limsup_bound"], "1/12")
        for key in ("contraction_bound", "exact_invariant", "perturbed_invariant", "exact_convergence"):
            self.assertIs(report[key], True)
        doc = json.loads(EXAMPLE.read_bytes())
        del doc["defect"]
        doc["map"][0].reverse()
        exact = self.invoke(doc)
        self.assertEqual(exact["result"], "certified")
        self.assertEqual(exact["q"], "1/4")
        self.assertEqual(exact["distance_limsup_bound"], "0")

    def test_two_way_coupling_mixed_term_and_unequal_radii(self):
        doc = {"radii": [2, 3], "defect": ["1/16", "1/4"],
               "map": [[{"coefficient": "-1/4", "powers": [0, 1]},
                        {"coefficient": "1/12", "powers": [1, 1]}],
                       [{"coefficient": 1, "powers": [1, 0]},
                        {"coefficient": "1/4", "powers": [0, 0]}]]}
        answer = self.invoke(doc)
        self.assertEqual(answer["axes"], [
            {"image_bound": "5/4", "exact_margin": "3/4", "perturbed_margin": "11/16", "row_gain": "7/8"},
            {"image_bound": "9/4", "exact_margin": "3/4", "perturbed_margin": "1/2", "row_gain": "2/3"}])
        self.assertEqual(answer["q"], "7/8")
        self.assertEqual(answer["distance_limsup_bound"], "2/3")
        doc["map"][1][0]["coefficient"] = "3/2"
        changed = self.invoke(doc)
        self.assertEqual(changed["q"], "1")
        self.assertEqual(changed["result"], "inconclusive")

    def test_expansion_and_invariant_noncontraction(self):
        doc = {"radii": ["1/2"], "map": [[{"coefficient": 2, "powers": [1]}]], "defect": ["1/1000000"]}
        answer = self.invoke(doc)
        self.assertEqual(answer["q"], "2")
        self.assertEqual(answer["defect_norm"], "1/500000")
        self.assertEqual(answer["result"], "inconclusive")
        self.assertIsNone(answer["distance_limsup_bound"])
        for key in ("contraction_bound", "exact_invariant", "perturbed_invariant", "exact_convergence"):
            self.assertIs(answer[key], False)
        doc["map"][0][0]["coefficient"] = -1
        del doc["defect"]
        answer = self.invoke(doc)
        self.assertTrue(answer["perturbed_invariant"])
        self.assertFalse(answer["contraction_bound"])
        self.assertEqual(answer["result"], "inconclusive")
        self.assertIsNone(answer["distance_limsup_bound"])

    def test_require_invariance_before_iteration(self):
        doc = {"radii": [1], "map": [[{"coefficient": "3/4", "powers": [0]}]], "defect": ["1/4"]}
        boundary = self.invoke(doc)
        self.assertEqual(boundary["q"], "0")
        self.assertEqual(boundary["result"], "certified")
        self.assertEqual(boundary["distance_limsup_bound"], "1/4")
        doc["defect"] = ["1/3"]
        exact_only = self.invoke(doc)
        self.assertTrue(exact_only["exact_convergence"])
        self.assertFalse(exact_only["perturbed_invariant"])
        self.assertEqual(exact_only["result"], "exact_only")
        self.assertIsNone(exact_only["distance_limsup_bound"])
        doc["map"][0][0]["coefficient"] = 2
        neither = self.invoke(doc)
        self.assertTrue(neither["contraction_bound"])
        self.assertFalse(neither["exact_convergence"])
        self.assertEqual(neither["result"], "inconclusive")
        self.assertIsNone(neither["distance_limsup_bound"])

    def test_exact_decisions_closer_than_binary64_spacing(self):
        n = 999999999998
        for shift, result in ((1, "certified"), (0, "inconclusive"), (-1, "inconclusive")):
            doc = {"radii": [1], "map": [[{"coefficient": f"{n-1}/{n}", "powers": [1]},
                                         {"coefficient": f"1/{n+shift}", "powers": [1]}]]}
            answer = self.invoke(doc)
            self.assertEqual(answer["q"], str(1 - Fraction(shift, n*(n+shift))))
            self.assertEqual(answer["result"], result)
            self.assertEqual(answer["exact_invariant"], shift >= 0)

    def test_cancellation_can_make_the_certificate_conservative(self):
        terms = [{"coefficient": 1, "powers": [1]}, {"coefficient": -1, "powers": [1]}]
        answer = self.invoke({"radii": [1], "map": [terms]})
        self.assertEqual(answer["result"], "inconclusive")
        self.assertEqual(answer["q"], "2")
        self.assertEqual(self.invoke({"radii": [1], "map": [[]]})["result"], "certified")

    def test_compare_explicit_jacobians(self):
        rng = random.Random(9052)
        for n in range(1, 9):
            radii = [Fraction(rng.randint(1, 4), rng.randint(2, 5)) for _ in range(n)]
            rows, gains = [], []
            for i in range(n):
                terms = []
                partials = [Fraction(0)] * n
                for k in range(16):
                    indices = rng.choices(range(n), k=k % 9)
                    powers = [indices.count(j) for j in range(n)]
                    c = Fraction(rng.randint(-4, 4), rng.randint(1, 13))
                    terms.append({"coefficient": str(c), "powers": powers})
                    for p, j in enumerate(indices):
                        others = indices[:p] + indices[p+1:]
                        partials[j] += abs(c) * prod(radii[t] for t in others)
                rows.append(terms)
                gains.append(sum(d*r for d, r in zip(partials, radii)) / radii[i])
            answer = self.invoke({"radii": list(map(str, radii)), "map": rows})
            self.assertEqual([r["row_gain"] for r in answer["axes"]], list(map(str, gains)))
            self.assertEqual(answer["q"], str(max(gains)))

    def test_extreme_legal_input(self):
        big = 999999999999
        terms = [{"coefficient": big, "powers": [8] + [0]*7}] * 16
        report = self.invoke({"radii": [big]*7 + [f"1/{big}"], "map": [terms]*8})
        self.assertEqual(report["q"], str(128 * big**10))

    def test_input_errors(self):
        for raw, error in ((b'{"radii":[],"radii":[]}', "duplicate"),
                           (b'{"map":[[{"powers":1,"powers":2}]]}', "duplicate"),
                           (b"[", "JSON"), (b"["*5000, "JSON"), (b"\xff", "utf-8"),
                           (b" "*131073, "too large"), (b"9"*13000, "12 digits")):
            self.invoke(raw, error)
        for bad in (False, True, 0, -1, "0", "1/0", "1/-2", "1/02", "2.3", "1e1", "９",
                    "1000000000000", 0.5, None, float("nan"), float("inf"), float("-inf")):
            self.invoke({"radii": [bad], "map": [[]]}, "radii[0]")
        term = {"coefficient": 1, "powers": [1]}
        doc = {"radii": [1], "map": [[term]]}
        for patch, field in (({"extra": 0}, "Input"), ({"radii": []}, "radii"),
                             ({"radii": [1]*9}, "radii"), ({"map": []}, "map"),
                             ({"defect": []}, "defect"), ({"defect": [-1]}, "defect[0]"),
                             ({"defect": [False]}, "defect[0]"), ({"map": [[term]*17]}, "map[0]"),
                             ({"map": [[{}]]}, "map[0][0]")):
            self.invoke(doc | patch, field)
        for patch, field in (({"coefficient": True}, "coefficient"), ({"powers": []}, "powers"),
                             ({"powers": [-1]}, "powers[0]"), ({"powers": [9]}, "powers[0]"),
                             ({"powers": [True]}, "powers[0]"), ({"powers": ["2"]}, "powers[0]")):
            self.invoke(doc | {"map": [[term | patch]]}, "map[0][0]." + field)
        self.invoke({"radii": [1, 1], "map": [[], [term | {"powers": [4, 5]}]]}, "total degree")


if __name__ == "__main__":
    unittest.main()
