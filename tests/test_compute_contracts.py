"""Exercise compound ranking, rounding and dispatch defects through the installed checker interface."""

from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills"


def load(name):
    return runpy.run_path(str(ROOT / name / "scripts" / "check.py"))


TOP = load("design-algorithms")
NUM = load("verify-numerics")
KERNEL = load("optimize-kernels")


class ComputeTests(unittest.TestCase):
    def test_examples_preserve_inputs_and_reject_bad_neighbor(self):
        for module, signal in ((TOP, "omitted better"), (NUM, "threshold crossing"), (KERNEL, "wrong result")):
            with self.subTest(signal=signal):
                policy, good, bad = module["example"]()
                before = deepcopy((policy, good, bad))
                witness = module["check"](policy, good)
                self.assertTrue(witness)
                self.assertEqual(json.loads(json.dumps(witness, allow_nan=False)), witness)
                with self.assertRaisesRegex(ValueError, signal):
                    module["check"](policy, bad)
                self.assertEqual(before, (policy, good, bad))
                for malformed in [None, True, [], {}, 1, "pass", {"extra": 0}]:
                    with self.assertRaises(ValueError):
                        module["check"](malformed, good)
                    with self.assertRaises(ValueError):
                        module["check"](policy, malformed)
                for target, other in [(policy, good), (good, policy)]:
                    for key in target:
                        for invalid in (None, False, [], {}, 0.5):
                            changed = {**target, key: invalid}
                            with self.assertRaises(ValueError, msg=key):
                                if target is policy:
                                    module["validate"](changed)
                                else:
                                    module["check"](other, changed)

    def test_four_record_sharding_against_independent_full_sort(self):
        """A coarse order followed by truncation can drop local winners within the transfer cap."""
        violations = wrong = cases = 0
        for scores, owners, k in product(product(range(4), repeat=4), product(range(2), repeat=4), range(1, 5)):
            shards = [[i for i, owner in enumerate(owners) if owner == group] for group in (0, 1)]
            policy = {"scores": list(scores), "shards": shards, "k": k, "tie": "id-asc"}
            exact = sorted(range(4), key=lambda i: (-scores[i], i))
            selected = [[i for i in exact if i in shard][:k] for shard in shards]
            facts = {"sent": [local[::-1] for local in selected], "result": exact[:k]}
            witness = TOP["check"](policy, facts)
            self.assertLessEqual(witness["transferred"], 2 * k)

            coarse = [sorted(shard, key=lambda i: -(scores[i] // 2))[:k] for shard in shards]
            result = [i for i in exact if i in coarse[0] + coarse[1]][:k]
            wrong += result != exact[:k]
            cases += 1
            if coarse == selected:
                continue
            if any(set(a) != set(b) for a, b in zip(selected, coarse)):
                with self.assertRaisesRegex(ValueError, "omitted better"):
                    TOP["check"](policy, {"sent": coarse, "result": result})
                violations += 1
            else:
                TOP["check"](policy, {"sent": coarse, "result": result})
        self.assertEqual((cases, wrong), (16384, 1012))
        self.assertGreater(violations, wrong)  # A lost local winner may be irrelevant to this global cutoff.

    def test_global_tie_order_empty_shard_and_partition_validation(self):
        policy = {"scores": [-3, -3, -3], "shards": [[0, 2], [], [1]], "k": 2, "tie": "id-desc"}
        good = {"sent": [[0, 2], [], [1]], "result": [2, 1]}
        self.assertEqual(TOP["check"](policy, good)["transferred"], 3)
        for result in ([1, 2], [2, 0], [2, 2], [2, True], [2], [2, 9]):
            with self.assertRaises(ValueError):
                TOP["check"](policy, {**good, "result": result})
        for shards in ([[0], [2]], [[0], [1], [1]], [[0, 1, 3]], [[0, 1, 2.0]]):
            with self.assertRaises(ValueError):
                TOP["validate"]({**policy, "shards": shards})
        for sent in ([[0, 2], [1]], [[0, 2], [], [1, 1]], [[0, 1], [], [2]]):
            with self.assertRaises(ValueError):
                TOP["check"](policy, {**good, "sent": sent})

    def test_error_boundary_is_exact_including_equality(self):
        policy = {"unit": "counts", "threshold": 1, "max_error": "1/3", "reference": [0, 1, 2]}
        good = {"unit": "counts", "values": ["-1/3", "3/3", "7/3"], "decisions": [False, True, True]}
        self.assertEqual(NUM["check"](policy, good)["worst_error"], "1/3")
        with self.assertRaisesRegex(ValueError, "threshold crossing"):
            NUM["check"](policy, {**good, "values": [0, "9007199254740992/9007199254740993", 2]})
        with self.assertRaisesRegex(ValueError, "exceeds"):
            NUM["check"](policy, {**good, "values": ["333333333333333334/1000000000000000000", 1, 2]})
        for v in ("1/0", "NaN", "1e900", "1/-2", "1" * 81, False, 0.0, 1 << 300):
            with self.assertRaises(ValueError):
                NUM["check"](policy, {**good, "values": [v, 1, 2]})
        for decisions in ([False, False, True], [False, 1, True], [False, True]):
            with self.assertRaises(ValueError):
                NUM["check"](policy, {**good, "decisions": decisions})
        with self.assertRaises(ValueError):
            NUM["check"](policy, {**good, "unit": "bytes"})

    def test_kernel_requires_partial_vector_fallback_complete_work_and_every_pair(self):
        policy, good, _ = KERNEL["example"]()
        self.assertEqual(KERNEL["check"](policy, good)["min_observed_saving_bps"], 500)
        for field, value in (("reference", [1, 4, 9, 16]), ("width", 8), ("calls", True)):
            with self.assertRaises(ValueError):
                KERNEL["validate"]({**policy, field: value})
        for field, value in (("pairs", good["pairs"][:1]), ("workload_sha256", "b" * 64),
                             ("fast", good["fast"][:4]), ("fallback", [True, 4, 9, 16, 25]),
                             ("fallback", [1, 4, 9, 16, 0])):
            with self.assertRaises(ValueError):
                KERNEL["check"](policy, {**good, field: value})
        for side in ("baseline", "candidate"):
            for field, value in (("offered", 11), ("correct", 9), ("ns", 0), ("correct", 10.0)):
                changed = deepcopy(good)
                changed["pairs"][0][side][field] = value
                with self.assertRaisesRegex(ValueError, field):
                    KERNEL["check"](policy, changed)
        good["pairs"][1]["candidate"]["ns"] = 951
        with self.assertRaisesRegex(ValueError, r"pairs\[1\].*below"):
            KERNEL["check"](policy, good)


if __name__ == "__main__":
    unittest.main()
