"""Exact finite checks of the four worked examples in the theory guides."""

from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations, product
from math import prod
import unittest


BITS = (0, 1)


class TheoryExamples(unittest.TestCase):
    def test_unseen_label_and_strict_risk_threshold(self):
        epsilon = Fraction(1, 4)
        delta = Fraction(1, 8)

        def risks(n, p, label):
            wrong = failed = 0
            for sample in product(BITS, repeat=n):
                mass = prod(p if x else 1 - p for x in sample)
                for coin in BITS:
                    prediction = next((label for x in sample if x), coin)
                    if prediction != label:
                        wrong += mass * Fraction(1, 2)
                        if p > epsilon:
                            failed += mass * Fraction(1, 2)
            return wrong, failed

        for label in BITS:
            for n, limit in [(4, Fraction(81, 512)), (5, Fraction(243, 2048))]:
                # At equality only the probability of guessing the wrong label
                # agrees with the right-hand limit of the failure probability.
                self.assertEqual(risks(n, epsilon, label), (limit, 0))
                self.assertEqual(risks(n, Fraction(1, 5), label)[1], 0)
                wrong, failed = risks(n, Fraction(13, 50), label)
                self.assertEqual(failed, wrong)
                self.assertLess(failed, limit)
                self.assertEqual(failed <= delta, n == 5)
                self.assertEqual(limit <= delta, n == 5)

    def test_pooled_ranks_can_hide_a_missing_update(self):
        ranks = Counter()
        for bits in product(BITS, repeat=3):
            for order in permutations(range(3)):
                ranked = sorted(order, key=bits.__getitem__)
                ranks[ranked.index(0)] += 1
        self.assertEqual(ranks, {0: 16, 1: 16, 2: 16})

        joint = [(b, b ^ (i == 0), b ^ (j == 0))
                 for b, i, j in product(BITS, range(10), range(10))]
        pooled = Fraction(sum(y for _, _, y in joint), len(joint))
        self.assertEqual(pooled, Fraction(1, 2))
        for observed, ones in [(0, 9), (1, 41)]:
            cases = [(b, y) for b, x, y in joint if x == observed]
            posterior = Fraction(sum(b for b, _ in cases), len(cases))
            match = posterior if observed else 1 - posterior
            broken_match = Fraction(sum(b == observed for b in BITS), len(BITS))
            forecast = Fraction(sum(y for _, y in cases), len(cases))
            self.assertEqual(match, Fraction(9, 10))
            self.assertEqual(broken_match, Fraction(1, 2))
            self.assertEqual(forecast, Fraction(ones, 50))
            self.assertEqual(forecast >= Fraction(3, 4), observed == 1)
            self.assertLess(pooled, Fraction(3, 4))

    def test_side_information_at_the_encoder(self):
        cases = [(pair, x) for pair in combinations(range(3), 2) for x in pair]

        def decodable(encode):
            observations = {(pair, encode(pair, x)) for pair, x in cases}
            return len(observations) == len(cases)

        self.assertFalse(decodable(lambda pair, x: 0))
        self.assertTrue(decodable(lambda pair, x: pair.index(x)))
        for messages, expected in [(2, 0), (3, 6)]:
            codes = product(range(messages), repeat=3)
            possible = sum(decodable(lambda pair, x: code[x]) for code in codes)
            self.assertEqual(possible, expected)

    def test_randomized_detection_on_each_fixed_input(self):
        for n in range(1, 9):
            minimum = (n + 1) // 2
            for q in (minimum - 1, minimum):
                subsets = list(combinations(range(n), q))
                # Each deterministic zero transcript ending in "absent" must
                # also miss every singleton outside the queried positions.
                for k in range(q + 1):
                    for queried in combinations(range(n), k):
                        indistinguishable = sum(not any(i == j for i in queried) for j in range(n))
                        self.assertGreaterEqual(indistinguishable, n - q)

                runs = list(product(subsets, range(3)))
                errors = []
                for position in [None, *range(n)]:
                    misses = sum((position in probes or coin == 0) != (position is not None)
                                 for probes, coin in runs)
                    errors.append(Fraction(misses, len(runs)))
                self.assertEqual(errors[0], Fraction(1, 3))
                lower = Fraction(2, 3) * (1 - Fraction(q, n))
                self.assertEqual(errors[1:], [lower] * n)
                self.assertEqual(max(errors) <= Fraction(1, 3), q == minimum)
                costs = [0 if coin == 0 else len(probes) for probes, coin in runs]
                self.assertEqual(Fraction(sum(costs), len(costs)), Fraction(2 * q, 3))


if __name__ == "__main__":
    unittest.main()
