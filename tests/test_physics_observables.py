"""Replay the standalone physical observation examples and check their handoffs."""

from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    SKILLS = Path(sys.argv[2]).resolve()
    del sys.argv[1:]
SURVEY = "validate-observation-models"
INVERSE = "bound-inverse-problems"
COMPARISON = "test-measurement-consistency"
SECTORS = "validate-ensemble-sampling"
RATES = "validate-rare-event-rates"
TRANSPORT = "verify-radiative-transfer"
THERMAL = "validate-equations-of-state"


def functions(skill):
    return run_path(str(SKILLS / skill / "scripts" / "example.py"))


def replay(skill):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / skill
        shutil.copytree(SKILLS / skill, root)
        command = "scripts/example.py"
        guide = (root / "SKILL.md").read_text(encoding="utf-8")
        if f"python3 -IB {command}" not in guide:
            raise AssertionError(f"{skill}/SKILL.md: restore or update the example command")
        output = subprocess.check_output([sys.executable, "-IB", command], cwd=root, timeout=10)
        return json.loads(output)


class ObservationTests(unittest.TestCase):
    def test_detections_and_losses(self):
        report = replay(SURVEY)
        self.assertEqual(report["survey"]["conditional"], ["4/5", "1/5"])
        self.assertEqual(report["survey"]["missed"], "3")
        self.assertEqual(report["blind"]["blind"], [1])
        observe = functions(SURVEY)["observe"]
        rows = (("1/2", "1/4"), ("1/2", "1/4"))
        result = observe((4, 6), rows, exposure=2, background=(1, 0))
        self.assertEqual(result["expected"], (8, 7))
        self.assertEqual(sum(result["conditional"]), 1)
        self.assertEqual(result["missed"] + sum(result["expected"]), 21)
        empty = observe((4, 6), rows, exposure=0)
        self.assertEqual(empty["blind"], (0, 1))
        self.assertIsNone(empty["conditional"])
        for invalid in (((1,),), ((1, 1), (0, "1/1000")), ((-1, 0),)):
            with self.assertRaises(ValueError):
                observe((1, 1), invalid)
        with self.assertRaises(ValueError):
            observe((1, 1), rows, background=(0,))

    def test_sharp_linear_targets(self):
        report = replay(INVERSE)
        self.assertEqual([end[0] for end in report["x"]], ["0", "1"])
        self.assertEqual([end[0] for end in report["sum"]], ["1", "1"])
        bounds = functions(INVERSE)["bounds"]
        # For these integral rows the strip with half-integral endpoints intersects
        # the unit edges on the half-step grid, so enumeration is an independent oracle.
        grid = (0, Fraction(1, 2), 1)
        for a, b, t in product((-1, 0, 1), (-1, 0, 1), (-2, 0, 1, 2)):
            for r in (0, Fraction(1, 2)):
                answers = [(2*x-y, (x, y)) for x, y in product(grid, repeat=2)
                           if abs(a*x+b*y-t) <= r]
                expected = (min(answers), max(answers)) if answers else None
                self.assertEqual(bounds((a, b), t, r, (2, -1)), expected)
        with self.assertRaises(ValueError):
            bounds((1, 1), 1, -1, (1, 0))

    def test_common_calibration_and_singular_covariance(self):
        report = replay(COMPARISON)
        self.assertEqual(report["shared"]["variance"], "1/5")
        self.assertEqual(report["independent"]["variance"], "2")
        contrast = functions(COMPARISON)["contrast"]
        # The same latent variable enters with amplitudes 2 and -3.
        opposite = contrast(6, 1, 4, 9, -6)
        self.assertEqual(opposite["variance"], (2+3)**2)
        self.assertEqual(opposite["squared_standardized"], 1)
        for a in (1, 2):
            singular = contrast(a, 1, 1, 1, 1)
            self.assertIsNone(singular["squared_standardized"])
            self.assertEqual(singular["deterministic_conflict"], a != 1)
        for cov in ("1.000000000001", "-1.000000000001"):
            with self.assertRaises(ValueError):
                contrast(3, 1, 1, 1, cov)

    def test_beam_to_detector_to_compatible_intensities(self):
        slab = functions(TRANSPORT)["slab"]
        observe = functions(SURVEY)["observe"]
        bounds = functions(INVERSE)["bounds"]
        # One unresolved bin, both incoming intensities between 0 and 1.
        # Take one photon-rate unit per transmitted intensity unit.
        row = (Fraction(1, 2), Fraction(1, 4))
        def counts(x, y):
            arrivals = [slab((z, 0, 0, 0), 1)[0] for z in (x, y)]
            return observe(arrivals, (row,), exposure=8, background=(1,))["expected"][0]

        datum = counts(0, 1)
        self.assertEqual(datum, 2)
        lo, hi = bounds((2, 1), datum - 1, 0, (1, 0))
        self.assertEqual((lo[0], hi[0]), (0, Fraction(1, 2)))
        for _, state in (lo, hi):
            self.assertEqual(counts(*state), datum)
        wrong = bounds((4, 2), datum - 1, 0, (1, 0))
        self.assertNotEqual(counts(*wrong[1][1]), datum)


class PhysicalModelTests(unittest.TestCase):
    def test_frozen_sector(self):
        report = replay(SECTORS)
        self.assertEqual(report["energy"]["equilibrium"], report["trapped_energy"]["conditional"])
        self.assertEqual(report["magnetization"]["equilibrium"], "0")
        self.assertEqual(report["trapped_magnetization"]["conditional"], "1")
        self.assertIsNone(report["trapped_magnetization"]["equilibrium"])
        mixture = functions(SECTORS)["mixture"]
        weights = {"up": 3, "down": 1, "unphysical": 0}
        self.assertEqual(mixture(weights, {"up": 1, "down": -1})["equilibrium"], Fraction(1, 2))
        self.assertIsNone(mixture(weights, {"unphysical": 1})["conditional"])
        for bad in ({}, {"up": -1, "down": 2}, {"up": 0}):
            with self.assertRaises(ValueError):
                mixture(bad, {})
        with self.assertRaises(ValueError):
            mixture(weights, {"other": 1})

    def test_rate_reference_and_changed_clock(self):
        report = replay(RATES)
        self.assertEqual(report["uniform"]["reference_time"], "1/2")
        self.assertEqual(report["uniform"]["sampled_time"], "1/20")
        self.assertEqual(report["uniform"]["recovered_time"], "1/2")
        self.assertIsNone(report["unequal"]["factor"])
        clock = functions(RATES)["clock"]
        for factor in (Fraction(1, 3), 1, 7):
            result = clock((1, 4), (factor, 4*factor))
            self.assertEqual(result["sampled_a"], Fraction(4, 5))
            self.assertEqual(result["sampled_time"] * factor, 1)
        self.assertIsNone(clock((1, 4), (2, 9))["recovered_time"])
        with self.assertRaises(ValueError):
            clock((1, 4), (2, 0))

    def test_slab_composition_and_polarization(self):
        report = replay(TRANSPORT)
        self.assertEqual(report["vacuum"][0], "10")
        self.assertEqual(report["absorption"], ["5", "3", "1", "1/2"])
        self.assertEqual(report["restored"], report["absorption"])
        optics = functions(TRANSPORT)
        slab, rotate = optics["slab"], optics["rotate"]
        beam = (5, 3, 4, 0)
        self.assertEqual(rotate(beam, 0, 1), (5, 4, -3, 0))
        self.assertEqual(slab(beam, 1, source=7)[0], 6)
        self.assertEqual(slab(slab(beam, 2, 3), 3, 3), slab(beam, 5, 3))
        self.assertEqual(slab((5, 0, 0, 0), 101, 5)[0], 5)
        with self.assertRaises(ValueError):
            slab((5, 3, 4, "1/1000"), 1)
        with self.assertRaises(ValueError):
            rotate(beam, 1, 1)

    def test_inconsistent_table_between_matching_nodes(self):
        report = replay(THERMAL)
        for index in (0, 2):
            self.assertEqual(report["drift"][index]["pressure"], report["consistent"][index]["pressure"])
            self.assertNotEqual(report["drift"][index]["maxwell_error"], "0")
        self.assertEqual(report["drift"][1]["pressure_error"], "-1/4")
        audit = functions(THERMAL)["audit"]
        for t, v in product((Fraction(1, 3), Fraction(7, 4), 3), (1, 2)):
            result = audit(t, v, drift=3)
            self.assertEqual(result["maxwell_error"], 3*(2*t-3))
            self.assertEqual(result["entropy_error"], 0)
            self.assertEqual(result["pressure_error"], 3*(t-1)*(t-2))
            self.assertEqual(result["heat_capacity"], t)
            self.assertEqual(result["pressure_volume_slope"], -2)
        with self.assertRaises(ValueError):
            audit(0, 1)


if __name__ == "__main__":
    unittest.main()
