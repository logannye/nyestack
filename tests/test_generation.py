"""Independent finite checks of the three offline study examples."""

from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"


class GenerationExamples(unittest.TestCase):
    def run_example(self, skill):
        result = subprocess.run(
            [sys.executable, "-IB", "scripts/example.py"], cwd=SKILLS / skill,
            capture_output=True, text=True, timeout=10, check=True,
        )
        return json.loads(result.stdout)

    def test_prompt_swaps_and_coverage_at_equal_draw_counts(self):
        runs = self.run_example("study-generative-models")
        self.assertEqual(set(runs), {"swapped", "faithful", "collapsed", "skewed"})
        for name, tickets, tv in [
            ("faithful", "AB", "0"), ("swapped", "CD", "0"),
            ("collapsed", "A", "1/2"), ("skewed", "AAAB", "1/4"),
        ]:
            with self.subTest(name=name):
                self.assertEqual(runs[name]["pooled_tv"], tv)
                self.assertEqual(runs[name]["valid"], "0" if name == "swapped" else "1")
                # Symmetry makes the two prompts equivalent. Enumerate ordered draws.
                for n in (1, 4):
                    hits = sum(len(set(seq) & set("AB")) for seq in product(tickets, repeat=n))
                    expected = Fraction(hits, 2 * len(tickets) ** n)
                    self.assertEqual(Fraction(runs[name]["expected_coverage"][str(n)]), expected)

    def test_proxy_win_can_reverse_while_verified_reward_helps(self):
        runs = self.run_example("study-post-training")
        self.assertEqual(set(runs), {"flawed", "verified"})
        for scorer, expectations in {
            "flawed": [("1/2", "3/10"), ("7/8", "3/8"), ("76/47", "12/47")],
            "verified": [("3/10", "3/10"), ("6/13", "6/13"), ("24/31", "24/31")],
        }.items():
            for factor, (reward, accuracy) in zip(("1", "2", "8"), expectations, strict=True):
                with self.subTest(scorer=scorer, factor=factor):
                    row = runs[scorer][factor]
                    self.assertEqual((row["mean_reward"], row["accuracy"]), (reward, accuracy))
                    # Independent draws beat each other only on discordant correctness.
                    win = Fraction(accuracy) * Fraction(7, 10)
                    loss = (1 - Fraction(accuracy)) * Fraction(3, 10)
                    self.assertEqual(row["against_prior"], {
                        "win": str(win), "loss": str(loss), "tie": str(1 - win - loss),
                    })

    def test_label_choice_depends_on_target_and_budget(self):
        runs = self.run_example("study-data-value")
        self.assertEqual(set(runs), {"10", "12"})
        # Bisectors at 14, 9, 11 and 13 send ties to the negative class.
        for cutoff, seed_errors, errors, uniform_gain, rival_gain in [
            ("10", [11, 13], {"18": [], "22": [11], "26": [11, 13]}, "0", -1),
            ("12", [13], {"18": [11], "22": [], "26": [13]}, "2/3", 1),
        ]:
            with self.subTest(cutoff=cutoff):
                row = runs[cutoff]
                self.assertEqual((row["cases"], row["median"], row["farthest"]), (14, 22, 18))
                self.assertEqual(row["seed"], {
                    "labels": 2, "correct": 14 - len(seed_errors), "misses": seed_errors,
                })
                self.assertEqual(row["additions"], {
                    p: {"labels": 3, "correct": 14 - len(misses), "misses": misses}
                    for p, misses in errors.items()
                })
                self.assertEqual(row["gain_over_seed"], 1)
                self.assertEqual(row["gain_over_uniform"], uniform_gain)
                self.assertEqual(row["gain_over_farthest"], rival_gain)


if __name__ == "__main__":
    unittest.main()
