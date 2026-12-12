"""Reconstruct the synthetic decisions by enumerating outcomes independently of the CLIs."""

from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


def example(skill):
    script = SKILLS / skill / "scripts" / "example.py"
    return json.loads(subprocess.check_output([sys.executable, "-IB", script], timeout=10))


def mean(values):
    cases = list(values)
    return Fraction(sum(cases), len(cases))


def hint_world(mandatory):
    # One novice per two experts. Independent draws for hint assignment and completion.
    for level, draw, rank in product(range(3), range(4), range(10)):
        novice = level == 0
        shown = (mandatory or draw < 3) if novice else draw == 0
        hidden_success = rank < (2 if novice else 8)
        shown_success = rank < (4 if novice else 9)
        yield novice, shown, int(hidden_success), int(shown_success)


class CausalExamples(unittest.TestCase):
    def test_selection_reverses_sign_and_unmeasured_causes_leave_it_open(self):
        result = example("identify-causal-effects")["overlap"]
        world = list(hint_world(False))
        observed = [(a, y1 if a else y0) for _, a, y0, y1 in world]
        crude = mean(y for a, y in observed if a) - mean(y for a, y in observed if not a)
        effect = mean(y1 - y0 for _, _, y0, y1 in world)
        self.assertLess(crude, 0)
        self.assertGreater(effect, 0)
        self.assertEqual(Fraction(result["observed_difference"]), crude)
        self.assertEqual(result["missing"], [])
        self.assertEqual(list(map(Fraction, result["effect_given_exchangeability"])), [effect, effect])

        # Vary only the unobserved potential outcome for each person.
        alternatives = [
            mean((y if a else other) - (1 - other if a else y) for a, y in observed)
            for other in (0, 1)
        ]
        self.assertLess(alternatives[0], 0)
        self.assertGreater(alternatives[1], effect)
        self.assertEqual(list(map(Fraction, result["effect_given_consistency_only"])), alternatives)

    def test_no_hidden_hint_in_novices(self):
        result = example("identify-causal-effects")["mandatory_for_novices"]
        world = list(hint_world(True))
        self.assertTrue(all(a for novice, a, _, _ in world if novice))
        self.assertEqual(result["missing"], [["novice", "hidden"]])
        effects = [
            mean(y1 - (missing if novice else y0) for novice, _, y0, y1 in world)
            for missing in (1, 0)
        ]
        self.assertLess(effects[0], 0)
        self.assertGreater(effects[1], 0)
        self.assertEqual(list(map(Fraction, result["effect_given_exchangeability"])), effects)

    def test_same_logs_admit_opposite_policy_rankings(self):
        result = example("evaluate-sequential-decisions")
        direct = Fraction(11, 20)
        self.assertEqual(Fraction(result["direct"]), direct)
        # Enumerate target-policy payouts in tenths, without logging weights.
        for name, clear, flagged in [
            ("approve_all", 8, (0, 10)),
            ("review_flags", 8, (4, 4)),
            ("review_all", 5, (4, 4)),
        ]:
            with self.subTest(name=name):
                row = result[name]
                values = [Fraction(sum([clear] * 3 + [flag]) - 4, 40) for flag in flagged]
                self.assertEqual(list(map(Fraction, row["value_bounds"])), values)
                self.assertIs(row["beats_direct_guaranteed"], min(values) > direct)
                if name == "approve_all":
                    self.assertEqual(row["unsupported"], [["flag", "approve"]])
                    self.assertEqual(Fraction(row["unsupported_mass"]), Fraction(1, 4))
                    self.assertEqual(Fraction(row["renormalized_value"]), Fraction(7, 10))
                    self.assertGreater(Fraction(row["renormalized_value"]), direct)
                    self.assertLess(values[0], direct)
                    self.assertLess(direct, values[1])
                else:
                    if name == "review_flags":
                        self.assertEqual(Fraction(row["value_bounds"][0]) - Fraction(1, 20), direct)
                    self.assertEqual(row["unsupported"], [])
                    self.assertEqual(Fraction(row["unsupported_mass"]), 0)
                    self.assertEqual(Fraction(row["renormalized_value"]), values[0])


if __name__ == "__main__":
    unittest.main()
