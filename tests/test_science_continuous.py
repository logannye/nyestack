"""Challenge the range, stability and differential equation guarantees at the public CLI."""

from fractions import Fraction as Q
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
RANGE = "certify-numerical-computation"
DYNAMICS = "analyze-dynamical-systems"
POISSON = "verify-differential-equations"


def example(skill):
    return tuple(json.loads((SKILLS / skill / "examples" / f"{name}.json").read_bytes())
                 for name in ("problem", "evidence"))


class ContinuousChecks(unittest.TestCase):
    def replay(self, skill, problem, evidence, status="verified"):
        with tempfile.TemporaryDirectory() as folder:
            for key, value in [("problem", problem), ("evidence", evidence)]:
                (Path(folder) / key).write_text(json.dumps(value), encoding="utf-8")
            run = subprocess.run([sys.executable, "-IB", RUNNER, skill, "problem", "evidence"],
                                 cwd=folder, capture_output=True, text=True, timeout=15)
        if status == "invalid":
            self.assertEqual(run.returncode, 2, run)
            self.assertNotIn("Traceback", run.stderr)
            self.assertTrue(run.stderr)
            self.assertEqual(run.stdout, "")
            return
        self.assertEqual(run.returncode, int(status != "verified"), run)
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], status, result)
        if skill == "bundle":
            return result["checks"]
        if status != "verified":
            self.assertTrue(result["details"]["reason"])
        return result["details"]

    def test_subdivision_can_settle_an_exact_threshold(self):
        p, e = example(RANGE)
        self.assertEqual(self.replay(RANGE, p, e)["enclosure"], ["0", "1/4"])
        weak = self.replay(RANGE, p, {"splits": []}, "unresolved")
        self.assertEqual(weak["cell_enclosure"], ["0", "1/2"])
        witness = self.replay(RANGE, dict(p, range=[0, "1/5"]), e, "refuted")
        self.assertEqual((witness["x"], witness["value"]), ("1/2", "1/4"))

    def test_equal_polynomials_require_definedness(self):
        def ratio(q):
            return dict(numerator=q, denominator=q, domain=[-1, 1], range=[1, 1])

        none, split = {"splits": []}, {"splits": [0]}
        self.replay(RANGE, ratio([1, 0, 1]), none, "unresolved")
        self.replay(RANGE, ratio([1, 0, 1]), split)
        self.replay(RANGE, ratio([0, 1]), split, "refuted")
        sign = self.replay(RANGE, ratio([1, 3]), none, "refuted")
        self.assertEqual(sign["cell"], ["-1", "1"])

    def test_unequal_degrees_and_negative_denominator(self):
        p = dict(numerator=[-1, 2, 0, 1], denominator=[-3, 1],
                 domain=[-2, 2], range=[-100, 100])
        result = self.replay(RANGE, p, {"splits": ["-5/4", 0, "7/5"]})
        lo, hi = map(Q, result["enclosure"])
        for j in range(-100, 101):
            x = Q(j, 50)
            self.assertTrue(lo <= (x**3 + 2*x - 1) / (x - 3) <= hi)
        constant = dict(p, numerator=[1], denominator=[-3], range=["-1/3", "-1/3"])
        self.assertEqual(self.replay(RANGE, constant, {"splits": []})["enclosure"], constant["range"])

    def test_split_and_problem_validation(self):
        for skill in (RANGE, POISSON):
            p, e = example(skill)
            self.replay(skill, p, {"splits": ["1/2", "2/4"]}, "invalid")
            self.replay(skill, p, {"splits": [0]}, "invalid")
            self.replay(skill, p, {"splits": [2]}, "invalid")
            self.replay(skill, dict(p, domain=[0, 0]), e, "invalid")
            self.replay(skill, dict(p, domain=[False, 1]), e, "invalid")
        self.replay(POISSON, p, dict(e, solution=[0]), "invalid")
        self.replay(POISSON, dict(p, tolerance=-1), e, "invalid")

    def test_shear_and_scaled_metric(self):
        p, e = example(DYNAMICS)
        self.assertEqual(self.replay(DYNAMICS, p, e)["energy_decay_lower"], "1/11")
        scaled = {"metric": [[3, 0], [0, 12]]}
        self.assertEqual(self.replay(DYNAMICS, p, scaled)["energy_decay_lower"], "1/11")
        for metric in ([[1, 0], [0, 1]], [[1, 0], [1, 4]], [[1, 2], [2, 4]]):
            self.replay(DYNAMICS, p, {"metric": metric}, "unresolved")
        self.replay(DYNAMICS, p, {"metric": [[1]]}, "invalid")
        self.replay(DYNAMICS, dict(p, time="unknown"), e, "invalid")

    def test_separate_energies_miss_a_switching_instability(self):
        a, b = [[0, 2], [0, 0]], [[0, 0], [2, 0]]
        pa, pb = {"metric": [[1, 0], [0, 5]]}, {"metric": [[5, 0], [0, 1]]}
        for x, y, evidence in ((a, b, pa), (b, a, pb)):
            p = dict(time="discrete", matrices=[x])
            self.replay(DYNAMICS, p, evidence)
            failed = self.replay(DYNAMICS, dict(p, matrices=[x, y]), evidence, "unresolved")
            self.assertEqual(failed["mode"], 1)

    def test_continuous_and_discrete_time_are_distinct(self):
        metric = {"metric": [[1]]}
        p = dict(matrices=[[[-2]], [["-1/3"]]], time="continuous")
        self.assertEqual(self.replay(DYNAMICS, p, metric)["energy_decay_lower"], "2/3")
        self.replay(DYNAMICS, dict(p, time="discrete"), metric, "unresolved")
        self.replay(DYNAMICS, dict(p, matrices=[[[0]]]), metric, "unresolved")
        self.replay(DYNAMICS, dict(time="discrete", matrices=[[[1]]]), metric, "unresolved")

    def test_exact_two_dimensional_energy_test_against_principal_minors(self):
        checks, evidence, expected = [], {}, {}
        for i, (a, b, c) in enumerate(itertools.product((-1, 0, 1), repeat=3)):
            name = f"m{i}"
            mat = [[a, b], [c, -1]]
            checks.append(dict(id=name, skill=DYNAMICS, problem=dict(time="continuous", matrices=[mat])))
            evidence[name] = {"metric": [[1, 0], [0, 1]]}
            # The negative derivative of x²+y² has diagonal -2a, 2 and cross term -2(b+c)xy.
            positive = -2*a > 0 and -4*a > (b + c)**2
            expected[name] = "verified" if positive else "unresolved"
        results = self.replay("bundle", dict(version=1, checks=checks), evidence, "unresolved")
        self.assertEqual({k: v["status"] for k, v in results.items()}, expected)

    def test_zero_residual_does_not_fix_wrong_boundary_values(self):
        p = dict(forcing=[0], solution=[0], domain=[0, 1], boundary=[0, 1], tolerance=0)
        e = {"splits": []}
        self.assertEqual(self.replay(POISSON, p, e, "refuted")["boundary_error"], "1")
        self.replay(POISSON, dict(p, solution=[0, 1]), e)
        shifted = dict(p, forcing=[0, -6], solution=[1, -2, 0, 1], domain=[-1, 2], boundary=[2, 5])
        self.assertEqual(self.replay(POISSON, shifted, e)["uniform_bound"], "0")

    def test_dirichlet_length_squared_and_residual_sign(self):
        p, e = example(POISSON)
        self.assertEqual(self.replay(POISSON, p, e)["uniform_bound"], "1/40")
        witness = self.replay(POISSON, dict(p, tolerance="1/41"), e, "refuted")
        self.assertEqual((witness["x"], witness["error"]), ("1/2", "1/40"))
        large = dict(p, domain=[-2, 2], solution=[0], tolerance=2)
        witness = self.replay(POISSON, large, e, "refuted")
        self.assertEqual((witness["uniform_bound"], witness["error"]), ("4", "4"))
        self.replay(POISSON, dict(p, forcing=[-2]), e, "refuted")

    def test_residual_subdivision_and_a_missed_interior_error(self):
        p = dict(domain=[0, 1], forcing=[0, 1, -1], solution=[0], boundary=[0, 0], tolerance="1/16")
        self.replay(POISSON, p, {"splits": []}, "unresolved")
        self.replay(POISSON, p, {"splits": ["1/2"]})
        # x(1-x)(1-2x) vanishes at both endpoints and the midpoint.
        p.update(forcing=[0], solution=[0, 1, -3, 2], tolerance=0)
        self.replay(POISSON, p, {"splits": []}, "unresolved")
        self.replay(POISSON, p, {"splits": ["1/2"]}, "refuted")

    def test_relaxation_error_agrees_with_analytic_range_and_poisson(self):
        # The scalar defect c-1 contracts by 1/2 under c <- (c+1)/2.
        approx, cells = example(POISSON)
        shape, splits = example(RANGE)
        checks = [
            dict(id="iteration", skill=DYNAMICS, problem=dict(time="discrete", matrices=[[["1/2"]]])),
            dict(id="shape", skill=RANGE, problem=shape),
            dict(id="error", skill=POISSON, problem=approx),
        ]
        certificates = dict(iteration={"metric": [[1]]}, shape=splits, error=cells)
        out = self.replay("bundle", dict(version=1, checks=checks), certificates)
        energy = Q(out["iteration"]["details"]["energy_decay_lower"])
        self.assertEqual(1 - energy, Q(1, 2)**2)
        c = (Q(4, 5) + 1) / 2
        self.assertEqual(list(map(Q, approx["solution"])), [c*x for x in shape["numerator"]])
        amplitude = Q(out["shape"]["details"]["enclosure"][1])
        self.assertEqual(Q(out["error"]["details"]["uniform_bound"]), (1 - c) * amplitude)
        approx["solution"] = [0, "4/5", "-4/5"]
        self.replay("bundle", dict(version=1, checks=checks), certificates, "refuted")
