"""Check composition witnesses against independent finite models at the public Python boundary."""

from itertools import product
from pathlib import Path
import re
import runpy
import unittest


MODULE = Path(__file__).resolve().parents[1] / "skills/compose-guarantees/scripts/predicates.py"
api = runpy.run_path(str(MODULE))
validate = api["validate"]
evaluate = api["evaluate"]

STARTUP = {"kind": "startup", "services": ["a", "b", "c"]}
BUDGET = {"kind": "budget", "unit": "MiB", "limit": 10,
          "phases": {"old": ["v1"], "new": ["v2"], "overlap": ["v1", "v2"]}}
PHASES = {"old": {"v1": 7}, "new": {"v2": 3}, "overlap": {"v1": 7, "v2": 3}}
INTERVAL = {"kind": "interval", "unit": "bytes", "min": 1, "max": 8}


def terminal_states(needs, ready=frozenset()):
    """Explore every maximal cold-start schedule. A step makes one enabled service persistently ready."""
    enabled = [s for s, deps in needs.items() if s not in ready and ready.issuperset(deps)]
    if not enabled:
        yield ready
    for service in enabled:
        yield from terminal_states(needs, ready | {service})


class StartupTests(unittest.TestCase):
    def test_all_512_graphs_including_self_loops(self):
        names = STARTUP["services"]
        successes = 0
        for bits in product((0, 1), repeat=9):
            needs = {name: [] for name in names}
            for present, (name, dep) in zip(bits, product(names, repeat=2)):
                if present:
                    needs[name].append(dep)
            with self.subTest(needs=needs):
                final = list(terminal_states(needs))
                if all(state == set(names) for state in final):
                    successes += 1
                    rank = evaluate(STARTUP, {"needs": needs})["rank"]
                    self.assertEqual(set(rank), set(names))
                    for service in names:
                        self.assertIs(type(rank[service]), int)
                        self.assertIn(rank[service], range(len(names)))
                        for dep in needs[service]:
                            self.assertLess(rank[dep], rank[service])
                else:
                    with self.assertRaisesRegex(ValueError, "cycle") as error:
                        evaluate(STARTUP, {"needs": needs})
                    path = re.search(r"\b[abc](?: -> [abc])+\b", str(error.exception))
                    self.assertIsNotNone(path)
                    cycle = path.group().split(" -> ")
                    self.assertEqual(cycle[0], cycle[-1])
                    for service, dep in zip(cycle, cycle[1:]):
                        self.assertIn(dep, needs[service])
                        self.assertTrue(all(service not in state for state in final))
        self.assertEqual(successes, 25)

    def test_three_edits_only_the_full_set_fails_both_rules(self):
        names = STARTUP["services"]
        rule = dict(BUDGET, limit=2, phases={"peak": names})
        for a, b, c in product((0, 1), repeat=3):
            facts = {"needs": {"a": ["b"] * a, "b": ["c"] * b, "c": ["a"] * c}}
            budget = {"unit": "MiB", "phases": {"peak": dict(a=a, b=b, c=c)}}
            with self.subTest(edits=(a, b, c)):
                if a and b and c:
                    with self.assertRaisesRegex(ValueError, "cycle"):
                        evaluate(STARTUP, facts)
                    with self.assertRaisesRegex(ValueError, "peak.*3 MiB.*2 MiB"):
                        evaluate(rule, budget)
                else:
                    self.assertEqual(set(evaluate(STARTUP, facts)["rank"]), set(names))
                    self.assertEqual(evaluate(rule, budget)["totals"], {"peak": a + b + c})

    def test_deep_chain_and_service_bound(self):
        names = [f"node{i:04}" for i in range(4096)]
        needs = {name: names[i+1:i+2] for i, name in enumerate(names)}
        rule = dict(STARTUP, services=names)
        expected = dict(zip(reversed(names), range(4096)))
        self.assertEqual(evaluate(rule, {"needs": needs}), {"rank": expected})
        with self.assertRaisesRegex(ValueError, "4096"):
            validate(dict(rule, services=names + ["x"]))

    def test_service_coverage_and_unique_edges(self):
        good = {"a": ["c", "b"], "b": [], "c": []}
        shuffled = {"c": [], "b": [], "a": ["b", "c"]}
        witness = evaluate(STARTUP, {"needs": good})
        self.assertEqual(witness, evaluate(STARTUP, {"needs": shuffled}))
        self.assertEqual(good["a"], ["c", "b"])
        for bad in ({"a": [], "b": []}, dict(good, x=[]), dict(good, a=["b", "b"]),
                    dict(good, a=["x"]), dict(good, a="b"), dict(good, a=[{}])):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "facts.needs"):
                evaluate(STARTUP, {"needs": bad})


class BudgetTests(unittest.TestCase):
    def test_every_phase_must_fit_including_overlap(self):
        facts = {"unit": "MiB", "phases": PHASES}
        self.assertEqual(evaluate(BUDGET, facts),
                         {"unit": "MiB", "limit": 10, "totals": {"old": 7, "new": 3, "overlap": 10}})
        for phase, member in (("old", "v1"), ("new", "v2"), ("overlap", "v2")):
            phases = {**PHASES, phase: {**PHASES[phase], member: 11}}
            with self.subTest(phase=phase), self.assertRaisesRegex(ValueError, f"{phase}.*10 MiB"):
                evaluate(BUDGET, dict(facts, phases=phases))
        over = dict(PHASES, overlap={"v1": 7, "v2": 4})
        with self.assertRaisesRegex(ValueError, "overlap.*11 MiB.*10 MiB"):
            evaluate(BUDGET, dict(facts, phases=over))

    def test_no_implicit_zero_or_capacity_override(self):
        facts = {"unit": "MiB", "phases": PHASES}
        for bad in (dict(facts, limit=100), dict(facts, unit="MB"), dict(facts, phases=[]),
                    dict(facts, phases={"old": {"v1": 0}, "new": {"v2": 0}}),
                    dict(facts, phases=dict(PHASES, overlap={"v1": 7})),
                    dict(facts, phases=dict(PHASES, overlap={"v1": 7, "v2": 3, "v3": 0})),
                    dict(facts, phases=dict(PHASES, other={}))):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "facts"):
                evaluate(BUDGET, bad)

    def test_small_capacities_and_exact_sums(self):
        for a, b, c in product(range(3), repeat=3):
            facts = {"unit": "MiB", "phases": {"peak": dict(a=a, b=b, c=c)}}
            occupied = {(name, slot) for name, n in zip("abc", (a, b, c)) for slot in range(n)}
            for limit in range(7):
                rule = dict(BUDGET, limit=limit, phases={"peak": list("abc")})
                with self.subTest(amounts=(a, b, c), limit=limit):
                    if len(occupied) > limit:
                        with self.assertRaisesRegex(ValueError, "peak"):
                            evaluate(rule, facts)
                    else:
                        self.assertEqual(evaluate(rule, facts)["totals"]["peak"], len(occupied))
        maximum = 2**63 - 1
        rule = dict(BUDGET, limit=maximum, phases={"peak": ["a", "b"]})
        with self.assertRaisesRegex(ValueError, str(maximum + 1)):
            evaluate(rule, {"unit": "MiB", "phases": {"peak": {"a": maximum, "b": 1}}})


class IntervalTests(unittest.TestCase):
    def test_all_225_pairs_of_closed_intervals_over_zero_through_four(self):
        intervals = [(i, j) for i in range(5) for j in range(i, 5)]
        for (lo, hi), (a, b) in product(intervals, repeat=2):
            rule = dict(INTERVAL, min=lo, max=hi)
            facts = {"unit": "bytes", "min": a, "max": b}
            with self.subTest(producer=(a, b), consumer=(lo, hi)):
                if set(range(a, b + 1)) <= set(range(lo, hi + 1)):
                    self.assertEqual(evaluate(rule, facts),
                                     {"unit": "bytes", "producer": [a, b], "consumer": [lo, hi]})
                else:
                    with self.assertRaisesRegex(ValueError, "producer.*consumer"):
                        evaluate(rule, facts)

    def test_empty_interval_unknown_unit_and_extra_fields(self):
        facts = {"unit": "bytes", "min": 1, "max": 8}
        for bad in (dict(facts, min=9), dict(facts, unit="Bytes"), dict(facts, optional=True),
                    {"unit": "bytes", "max": 8}):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "facts"):
                evaluate(INTERVAL, bad)


class SchemaTests(unittest.TestCase):
    def test_malformed_rules_cannot_be_disarmed_by_facts(self):
        for bad in (None, {}, {"kind": []}, dict(STARTUP, services=[]), dict(STARTUP, services=["a", "a"]),
                    dict(STARTUP, services=["a "]), dict(STARTUP, services=["x" * 97]),
                    dict(STARTUP, optional=True), dict(BUDGET, phases={}), dict(BUDGET, phases={"": ["a"]}),
                    dict(BUDGET, phases={"p": []}), dict(BUDGET, phases={"p": ["a", "a"]}),
                    dict(BUDGET, unit=""), dict(INTERVAL, max=0), dict(INTERVAL, unit=None)):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "rule"):
                    validate(bad)
                with self.assertRaisesRegex(ValueError, "rule"):
                    evaluate(bad, None)

    def test_require_bounded_natural_numbers_without_coercion(self):
        for value in (True, False, 0.0, "1", None, -1, 2**63, []):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "rule.limit.*integer"):
                    validate(dict(BUDGET, limit=value))
                with self.assertRaisesRegex(ValueError, "rule.min.*integer"):
                    validate(dict(INTERVAL, min=value))
                with self.assertRaisesRegex(ValueError, "facts.max.*integer"):
                    evaluate(INTERVAL, {"unit": "bytes", "min": 1, "max": value})
                phases = dict(PHASES, old={"v1": value})
                with self.assertRaisesRegex(ValueError, "facts.phases.old.v1.*integer"):
                    evaluate(BUDGET, {"unit": "MiB", "phases": phases})

    def test_phase_and_total_bounds(self):
        phases = {f"p{i}": ["x"] for i in range(256)}
        self.assertIsNone(validate(dict(BUDGET, phases=phases)))
        with self.assertRaisesRegex(ValueError, "256"):
            validate(dict(BUDGET, phases=dict(phases, extra=["x"])))
        sources = [f"s{i}" for i in range(256)]
        sinks = {f"t{i}": sources for i in range(256)}
        needs = {**sinks, **{s: [] for s in sources}}
        rule = dict(STARTUP, services=list(needs))
        self.assertIsNone(validate(dict(BUDGET, phases=sinks)))
        self.assertEqual(len(evaluate(rule, {"needs": needs})["rank"]), 512)
        sinks["t0"] = sources + ["other"]
        needs["s0"] = ["s1"]
        with self.assertRaisesRegex(ValueError, "65536"):
            validate(dict(BUDGET, phases=sinks))
        with self.assertRaisesRegex(ValueError, "65536"):
            evaluate(rule, {"needs": needs})


if __name__ == "__main__":
    unittest.main()
