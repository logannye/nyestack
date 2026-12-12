"""Independent controls for observed memory lifetimes, publication and crash cuts."""

from copy import deepcopy
from itertools import permutations, product
import json
from pathlib import Path
from runpy import run_path
import unittest


def observer(name):
    return run_path(str(Path(__file__).resolve().parents[1] / "skills" / name / "scripts/check.py"))


LIFETIME = observer("verify-memory-safety")
PUBLICATION = observer("verify-atomics")
CRASH = observer("verify-failure-atomicity")


class ObservationTests(unittest.TestCase):
    def test_adverse_examples_and_clean_replay(self):
        for module, failure in [(LIFETIME, "early free"), (PUBLICATION, "flag 1"), (CRASH, "torn")]:
            with self.subTest(module=module["__file__"]):
                policy, good, bad = module["example"]()
                original = deepcopy((policy, good, bad))
                witness = module["check"](policy, good)
                self.assertTrue(witness)
                self.assertEqual(json.loads(json.dumps(witness, allow_nan=False)), witness)
                with self.assertRaisesRegex(ValueError, failure):
                    module["check"](policy, bad)
                self.assertEqual(witness, module["check"](policy, good))
                self.assertEqual(original, (policy, good, bad))

    def test_required_shapes(self):
        for module in (LIFETIME, PUBLICATION, CRASH):
            policy, good, _ = module["example"]()
            for obj in (None, [], True, {}, 5, 1.0, "unknown"):
                with self.assertRaises(ValueError):
                    module["validate"](obj)
                with self.assertRaises(ValueError):
                    module["check"](obj, good)
                with self.assertRaises(ValueError):
                    module["check"](policy, obj)
            for key in policy:
                with self.assertRaises(ValueError):
                    module["check"]({**policy, key: []}, good)
            with self.assertRaises(ValueError):
                module["validate"]({**policy, "override": "optional"})
            with self.assertRaises(ValueError):
                module["check"](policy, {**good, "assume": "pass"})


class LifetimeTests(unittest.TestCase):
    def test_all_orders_of_two_delayed_callbacks(self):
        policy = {"buffer": "input.9", "owner": "client", "readers": ["a", "b"], "width": 8, "mode": "cancel"}
        start = [["allocate", "client", 32, 8], ["initialize", "client", 24],
                 ["borrow", "a"], ["borrow", "b"], ["cancel", "client"]]
        tail = [["read", "a", 16, 8], ["return", "a"], ["read", "b", 0, 24], ["return", "b"], ["free", "client"]]
        accepted = 0
        for order in permutations(range(5)):
            facts = {"buffer": "input.9", "events": start + [tail[i] for i in order]}
            if order[-1] == 4 and order.index(0) < order.index(1) and order.index(2) < order.index(3):
                result = LIFETIME["check"](policy, facts)
                self.assertEqual((result["peak_borrows"], result["reads_after_cancel"]), (2, 2))
                accepted += 1
            else:
                with self.assertRaises(ValueError, msg=order):
                    LIFETIME["check"](policy, facts)
        self.assertEqual(accepted, 6)

    def test_bounds_initialization_alignment_and_generation(self):
        policy, good, _ = LIFETIME["example"]()
        for index, event in [
            (0, ["allocate", "host", 64, 2]), (0, ["allocate", "host", 64, 6]),
            (1, ["initialize", "host", 65]), (1, ["initialize", "host", 45]),
            (2, ["borrow", "unexpected"]), (3, ["cancel", "callback"]),
            (4, ["read", "callback", 44, 8]), (4, ["read", "callback", 0, 0]),
            (4, ["read", "callback", 2, 4]), (4, ["read", "callback", 0, 1]),
            (4, ["read", "callback", False, 4]), (4, ["read", "callback", 0, 4.0]),
            (4, ["read", "callback", 0, 2**63]), (6, ["free", "callback"]),
        ]:
            trial = deepcopy(good)
            trial["events"][index] = event
            with self.assertRaises(ValueError, msg=event):
                LIFETIME["check"](policy, trial)
        with self.assertRaisesRegex(ValueError, "generation"):
            LIFETIME["check"](policy, {**good, "buffer": "frame.6"})
        for change in ({"width": True}, {"readers": ["x", "x"]}, {"readers": ["host"]}):
            with self.assertRaises(ValueError):
                LIFETIME["validate"]({**policy, **change})

    def test_cancel_requires_an_actual_late_read_and_sole_release(self):
        policy, good, _ = LIFETIME["example"]()
        events = good["events"]
        with self.assertRaisesRegex(ValueError, "early free"):
            LIFETIME["check"](policy, {**good, "events": events[:5] + events[-1:]})
        for order in ([0, 1, 2, 4, 3, 5, 6], [0, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4, 5, 6, 6],
                      [0, 1, 2, 3, 4, 5, 4, 6], [0, 1, 2, 3, 4, 5, 2, 6]):
            with self.assertRaises(ValueError, msg=order):
                LIFETIME["check"](policy, {**good, "events": [events[i] for i in order]})
        completed = {**good, "events": events[:3] + events[4:]}
        with self.assertRaisesRegex(ValueError, "untested"):
            LIFETIME["check"](policy, completed)
        self.assertEqual(LIFETIME["check"]({**policy, "mode": "complete"}, completed)["reads_after_cancel"], 0)


class AtomicTests(unittest.TestCase):
    def test_ordering_and_guard_matrix(self):
        for publish, observe, guard in product(("relaxed", "release", "seq_cst"),
                                               ("relaxed", "acquire", "seq_cst"), ("none", "same", "different")):
            policy, good, _ = PUBLICATION["example"]()
            threads = good["threads"]
            threads["worker"][1][2] = publish
            threads["ui"][0][2] = observe
            if guard != "none":
                for name, events in threads.items():
                    mutex = "lock1" if guard == "same" or name == "worker" else "lock2"
                    threads[name] = [["lock", mutex], *events, ["unlock", mutex]]
            if guard != "same" and "relaxed" in (publish, observe):
                with self.assertRaisesRegex(ValueError, "flag 1"):
                    PUBLICATION["check"](policy, good)
            else:
                self.assertEqual(sum(PUBLICATION["check"](policy, good).values()), 1)

    def test_mixed_readers_and_stale_observation(self):
        policy, good, _ = PUBLICATION["example"]()
        policy["readers"].append("audit")
        with self.assertRaisesRegex(ValueError, "every declared reader"):
            PUBLICATION["check"](policy, good)
        good["threads"]["audit"] = deepcopy(good["threads"]["ui"])
        self.assertEqual(PUBLICATION["check"](policy, good)["release_acquire"], 2)
        for change in ([["load", "ready", "relaxed", 1], ["load", "page", "relaxed", 1]],
                       [["load", "ready", "release", 1], ["load", "page", "relaxed", 1]],
                       list(reversed(good["threads"]["ui"])),
                       [["lock", "mu"], *good["threads"]["ui"], ["unlock", "other"]]):
            good["threads"]["audit"] = change
            with self.assertRaisesRegex(ValueError, "audit"):
                PUBLICATION["check"](policy, good)
        for operation, value in product(range(2), (0, True, 1.0, 2, None, {})):
            good["threads"]["audit"] = deepcopy(good["threads"]["ui"])
            good["threads"]["audit"][operation][3] = value
            with self.assertRaisesRegex(ValueError, "audit"):
                PUBLICATION["check"](policy, good)


class CrashTests(unittest.TestCase):
    def test_all_first_and_repeated_recovery_generations(self):
        policy, valid, _ = CRASH["example"]()
        for cut in policy["cuts"]:
            for bits in product((0, 1), repeat=4):
                def snapshot(start):
                    states = (policy["old"], policy["new"])
                    return {key: states[bits[start + i]][key] for i, key in enumerate(("data", "index"))}

                row = valid["readbacks"][cut]
                saved = dict(row)
                row.update(first=snapshot(0), reopen=snapshot(2))
                if sum(bits) == 4 or (sum(bits) == 0 and cut != "received"):
                    self.assertEqual(CRASH["check"](policy, valid)["after_ack"], 1)
                else:
                    with self.assertRaises(ValueError, msg=(cut, bits)):
                        CRASH["check"](policy, valid)
                valid["readbacks"][cut] = saved

    def test_absence_is_different_from_unknown(self):
        policy, valid, _ = CRASH["example"]()
        policy["old"]["index"] = None
        row = valid["readbacks"]["writing"]
        for field in ("first", "reopen"):
            row[field]["index"] = None
        self.assertEqual(CRASH["check"](policy, valid)["new_snapshots"], 2)
        del row["first"]["index"]
        with self.assertRaisesRegex(ValueError, "writing.first"):
            CRASH["check"](policy, valid)

    def test_complete_distinguishable_crash_matrix(self):
        policy, valid, _ = CRASH["example"]()
        for change in ({"new": policy["old"]}, {"ack": "writing"}, {"cuts": ["received", "received"]},
                       {"old": {"data": "g" * 64, "index": "a" * 64}}, {"cuts": ["one", {}]}):
            with self.assertRaises(ValueError):
                CRASH["validate"]({**policy, **change})
        for ack in (False, 1, 1.0):
            valid["readbacks"]["received"]["acknowledged"] = ack
            with self.assertRaisesRegex(ValueError, "received.acknowledged"):
                CRASH["check"](policy, valid)
        del valid["readbacks"]["received"]
        with self.assertRaisesRegex(ValueError, "matrix"):
            CRASH["check"](policy, valid)
