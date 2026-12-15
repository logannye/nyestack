"""Independent controls for sequence costs, automata, graph recognition and two extensions."""

from itertools import combinations, combinations_with_replacement, permutations, product
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
SCAN = SKILLS / "derive-amortized-bounds/scripts/example.py"
RESET = SKILLS / "analyze-automata-and-words/scripts/example.py"
FOREST = SKILLS / "derive-graph-decompositions/scripts/example.py"
CUTOFF = SKILLS / "analyze-minimal-counterexamples/scripts/cutoffs.py"
CURVES = SKILLS / "certify-geometric-realizations/scripts/construction_cost.py"


def replay(script):
    return json.loads(subprocess.check_output(
        [sys.executable, "-IB", "scripts/" + script.name], cwd=script.parents[1], timeout=10))


class Scans(unittest.TestCase):
    def test_counterexample_and_same_output_without_restarts(self):
        result = replay(SCAN)
        for name, advances, resets in [("restarts", [3, 7, 10, 13], [3, 6, 9]),
                                      ("separated_rows", [3, 4, 4, 4], [0, 0, 0])]:
            trace = result[name]
            self.assertEqual(trace["values"], list(range(16)))
            self.assertTrue(trace["correct_output"])
            self.assertEqual([r["advances"] for r in trace["rows"]], advances)
            self.assertEqual(trace["advances"], sum(advances))
            self.assertEqual(trace["resets"], resets)
            self.assertEqual(trace["telescoped"], 15 + sum(resets))
            self.assertEqual(trace["limit"], 32)
            self.assertIs(trace["refutes_limit"], sum(advances) > 32)

    def test_rank_oracle_including_ties_and_nonzero_offsets(self):
        scan = run_path(str(SCAN))["scan"]
        for n in range(1, 5):
            for x, y in product(combinations_with_replacement([-1, 0, 2], n), repeat=2):
                # Stable insertion position = number of prior sums at most the new sum.
                prior, start, total = [], 0, 0
                trace = scan(x, y)
                self.assertEqual(len(trace["rows"]), n)
                for i, a in enumerate(x):
                    future = start
                    for b in y:
                        rank = sum(old <= a + b for old in prior)
                        prior.append(a + b)
                        if i + 1 < n and a + b <= x[i + 1] + y[0]:
                            future = rank
                    self.assertEqual(trace["rows"][i], {"start": start, "end": rank,
                                                        "advances": rank - start})
                    total += rank - start
                    start = future
                self.assertEqual(trace["values"], sorted(prior))
                self.assertEqual(trace["advances"], total)
                self.assertEqual(trace["telescoped"], total)


class Words(unittest.TestCase):
    def test_pairwise_versus_common_budget(self):
        result = replay(RESET)
        words = ["".join(w) for length in range(5) for w in product("ab", repeat=length)]

        def follow(q, word):
            for letter in word:
                q = (q + 1) % 3 if letter == "a" else q % 2
            return q

        self.assertEqual(len(words), 31)
        self.assertCountEqual([tuple(p["states"]) for p in result["pairs"]], combinations(range(3), 2))
        for row in result["pairs"] + [{"states": range(3), "word": result["common"]}]:
            valid = [w for w in words if len({follow(q, w) for q in row["states"]}) == 1]
            self.assertIn(row["word"], valid)
            self.assertEqual(len(row["word"]), min(map(len, valid)))
        self.assertTrue(result["pairs_within_three"])
        self.assertFalse(result["common_within_three"])
        self.assertEqual(result["common"], "baab")

    def test_empty_word_and_impossible_reset_are_separate(self):
        reset = run_path(str(RESET))["shortest_reset"]
        self.assertEqual(reset({"x": (0,)}, [0]), "")
        self.assertIsNone(reset({"x": (1, 0)}, [0, 1]))
        self.assertEqual(reset({"x": (1, 1)}, [0, 1]), "x")
        for invalid in ({"a": (1, 0), "b": (0,)}, {"a": (0, 2)}, {"a": (True, 0)}):
            with self.assertRaises(ValueError):
                reset(invalid, [0, 1])

    def test_finite_domain_survives_missing_descent(self):
        result = replay(CUTOFF)
        good, partial = result["with_descent"], result["without_descent"]
        base = {"": 0, "a": 1, "b": 0, "aa": 2, "ab": 0, "ba": 1, "bb": 0}
        self.assertEqual(good["base"], base)
        self.assertEqual(partial["base"], base)
        self.assertTrue(partial["safe_through_two"])
        self.assertTrue(good["all_lengths_supported"])
        self.assertFalse(partial["all_lengths_supported"])
        self.assertCountEqual(partial["uncovered"], ["".join(w) for w in product("ab", repeat=3)])
        check = run_path(str(CUTOFF))["check"]
        certificate = result["certificate"]
        for candidate in ("", "baa", None):
            failed = check({**certificate, "baa": candidate})
            self.assertEqual(failed["uncovered"], ["baa"])
            self.assertFalse(failed["all_lengths_supported"])
        # The certificate can use another short word with the same endpoint.
        self.assertTrue(check({**certificate, "aaa": "ab"})["all_lengths_supported"])


class Recognition(unittest.TestCase):
    def test_failed_order_is_not_a_graph_obstruction(self):
        report = replay(FOREST)
        self.assertEqual(report["defective"], {"bad_vertex": 1, "later": [0, 2]})
        for key in ("supplied", "recovered"):
            self.assertIn(report[key]["colors"], ([1, 0, 1, 0], [0, 1, 0, 1]))
        self.assertCountEqual(report["cycle"]["obstruction"], range(4))

    def test_recognition_against_all_orders_on_small_graphs(self):
        api = run_path(str(FOREST))
        for n in range(5):
            possible = list(combinations(range(n), 2))
            for mask in product((False, True), repeat=len(possible)):
                edges = [e for e, present in zip(possible, mask) if present]
                graph = api["adjacency"](n, edges)
                neighbors = [set(v for edge in edges if u in edge for v in edge if v != u)
                             for u in range(n)]
                orders = []
                for order in permutations(range(n)):
                    valid = all(sum(order.index(v) > order.index(u) for v in neighbors[u]) <= 1
                                for u in range(n))
                    supplied = api["color_with_order"](graph, order)
                    self.assertEqual("colors" in supplied, valid)
                    if valid:
                        orders.append(order)
                result = api["recognize"](graph)
                if orders:
                    self.assertIn(tuple(result["order"]), orders)
                    colors = result["colors"]
                    self.assertEqual(len(colors), n)
                    self.assertTrue(set(colors) <= {0, 1})
                    self.assertTrue(all(colors[a] != colors[b] for a, b in edges))
                else:
                    residual = set(result["obstruction"])
                    self.assertTrue(residual)
                    self.assertTrue(all(len(residual & neighbors[v]) >= 2 for v in residual))

    def test_order_cannot_omit_or_repeat_a_vertex(self):
        api = run_path(str(FOREST))
        graph = api["adjacency"](3, [(0, 1)])
        for bad in ([1, 0], [0, 1, 1], [False, 1, 2]):
            with self.assertRaisesRegex(ValueError, "each vertex"):
                api["color_with_order"](graph, bad)


class Construction(unittest.TestCase):
    def test_geometry_and_cost_must_describe_one_construction(self):
        result = replay(CURVES)
        self.assertEqual(result["cheap_crossing"]["cost"], 0)
        self.assertFalse(result["cheap_crossing"]["simple"])
        self.assertTrue(result["slow_simple"]["simple"])
        self.assertEqual(result["slow_simple"]["cost"], 3)
        self.assertEqual(result["fast_simple"]["order"], result["slow_simple"]["order"])
        self.assertEqual(result["fast_simple"]["cost"], 1)
        self.assertTrue(result["missing_edge"]["simple"])
        self.assertFalse(result["missing_edge"]["shared_AB"])
        self.assertEqual([key for key, value in result.items() if value["accepted"]], ["fast_simple"])

    def test_exact_contacts_and_reversal(self):
        simple = run_path(str(CURVES))["simple"]
        square = [(0, 0), (2, 0), (2, 2), (0, 2)]
        for order in permutations(square):
            # In convex position, only rotations and reversals of the boundary are simple.
            valid = all(abs(square.index(a) - square.index(b)) in (1, 3)
                        for a, b in zip(order, order[1:]))
            self.assertEqual(simple(order), valid)
        self.assertTrue(simple([(0, 0), (1, 0), (2, 0), (1, 1)]))
        self.assertFalse(simple([(0, 0), (2, 0), (1, 0), (1, 1)]))
        self.assertFalse(simple([(0, 0), (1, 0), (2, 0)]))
        self.assertFalse(simple(square + [square[0]]))
        self.assertFalse(simple(square + [(1, 0)]))
        with self.assertRaisesRegex(ValueError, "integer"):
            simple([(0, 0), (1, 0), (0, 1.0)])


if __name__ == "__main__":
    unittest.main()
