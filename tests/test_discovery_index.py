"""Typed frontier behavior at public request, withdrawal and restart boundaries."""

from copy import deepcopy
from itertools import product
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

from discovery_index import SCHEMA, example, run
from engine_io import key


def resume(previous, *rows):
    return dict(schema=SCHEMA, snapshot=previous["snapshot"], expected=previous["head"],
                records=list(rows))


def offer(name, x="b", y="c", **updates):
    row = dict(example()["records"][0], id=name, claim=["R", x, y])
    return dict(row, **updates)


class DiscoveryIndexTests(unittest.TestCase):
    def advance(self, previous, *rows):
        result = run(resume(previous, *rows))
        cold = run(result["snapshot"])
        for field in cold.keys() - {"delta"}:
            self.assertEqual(result[field], cold[field], field)
        self.assertEqual(result["snapshot"]["records"], previous["snapshot"]["records"] + list(rows))
        self.assertEqual(result["head"], key(result["snapshot"]))
        self.assertFalse(result["grants_reuse"])
        return result

    def test_restart_partial_arrival_and_nearest_false_match(self):
        source = example()
        source["signature"]["d"] = ["Obj"]
        initial = run(source)
        partial, = initial["backward"]["q"]
        self.assertEqual(partial["bindings"], {"?x": "b"})
        self.assertEqual(partial["residual"], [["R", "b", "c"]])
        self.assertEqual(partial["selected"], ["r@1", None])
        near = self.advance(initial, offer("e", "d"))
        self.assertEqual(near["status"]["q"], "pending")
        self.assertEqual({tuple(a["selected"]) for a in near["backward"]["q"]},
                         {("r@1", None), (None, "e@1")})
        found = self.advance(near, offer("s"))
        complete, = [r for r in found["backward"]["q"] if not r["residual"]]
        self.assertEqual(complete["selected"], ["r@1", "s@1"])
        self.assertEqual(found["forward"]["s"], ["q"])
        wake, = found["delta"]["wake"]
        self.assertEqual((wake["question"], wake["supplier"], wake["slot"]), ("q@1", "s@1", 1))
        self.assertEqual(found["delta"]["reopen"], [])
        self.assertEqual(self.advance(found)["delta"], dict(wake=[], reopen=[]))

    def test_opaque_ids_ground_terms_and_repeated_variable(self):
        request = example()
        request["signature"]["f"] = ["Obj", "Obj"]
        r, q = request["records"]
        r.update(id=key(12), claim=["R", ["f", "a"], ["f", "a"]])
        q.update(id=key(39), recipient=key(42))
        route = q["routes"][0]
        route.update(needs=[["R", "?x", "?x"]])
        request["records"].append(offer("similar", ["f", "a"], "a"))
        result = run(request)
        found, = result["backward"][q["id"]]
        self.assertEqual(found["bindings"], {"?x": ["f", "a"]})
        self.assertEqual(result["forward"], {r["id"]: [q["id"]], "similar": []})
        route.update(bindings={"?x": "a"})
        missed, = run(request)["backward"][q["id"]]
        self.assertEqual(missed["residual"], [["R", "a", "a"]])
        self.assertEqual(missed["selected"], [None])

    def test_all_shared_witness_choices_against_cartesian_oracle(self):
        fixture = example()
        fixture["signature"].update(P=["Obj", "Prop"], Q=["Obj", "Prop"])
        r, q = fixture["records"]
        predicates = ("P", "Q", "P")
        q["routes"][0]["needs"] = [[p, "?x"] for p in predicates]
        pool = [dict(r, id=str(i), claim=[p, obj])
                for i, (p, obj) in enumerate([("P", "a"), ("P", "b"), ("P", "a"),
                                               ("Q", "b"), ("Q", "a")])]
        for mask in product((False, True), repeat=len(pool)):
            with self.subTest(mask=mask):
                rows = [r for r, keep in zip(pool, mask) if keep]
                result = run(dict(fixture, records=[q] + rows))
                expected = set()
                for obj in ("a", "b"):
                    columns = [[r["id"] + "@1" for r in rows if r["claim"] == [p, obj]] or [None]
                               for p in predicates]
                    for assignment in product(*columns):
                        if any(assignment):
                            expected.add((obj, assignment))
                if not expected:
                    expected.add((None, (None, None, None)))
                got = [(a["bindings"].get("?x"), tuple(a["selected"])) for a in result["backward"]["q"]]
                self.assertCountEqual(got, expected)
                for row in rows:
                    self.assertEqual(result["forward"][row["id"]], ["q"])

    def test_pins_and_direction(self):
        for field in ("language", "context", "policy"):
            request = example()
            s = offer("s")
            s["pins"][field] = key("different")
            request["records"].extend([s, offer("reverse", "c", "b")])
            result = run(request)
            self.assertEqual(result["status"]["q"], "pending")
            self.assertEqual(result["forward"], {"r": ["q"], "s": [], "reverse": []})
            restriction = offer("d", support=[["s@1"]])
            restricted = self.advance(result, restriction)
            self.assertEqual(restricted["issues"]["d@1"], [[field]])
            self.assertEqual(restricted["status"]["d"], "unsupported")

    def test_least_support_with_cycle_alternative_and_stale_parent(self):
        request = example()
        r, q = request["records"]
        r["support"] = [["s@1"], ["x@1", "x@1", "y@1"]]
        request["records"].extend([offer("s", support=[["r@1"]]), offer("x", "c", "a")])
        no_root = run(request)
        self.assertEqual(set(no_root["unsupported_cycle"]), {"r@1", "s@1"})
        self.assertEqual(no_root["status"]["s"], "unsupported")
        self.assertEqual(no_root["issues"]["r@1"][1], [None, None, "missing"])
        self.assertEqual(no_root["backward"]["q"][0]["slots"], [0, 1])
        y = offer("y", "c", "a")
        active = self.advance(no_root, y)
        self.assertEqual(active["status"]["q"], "candidate")
        self.assertEqual(active["support"]["r@1"]["route"], 1)
        self.assertEqual(active["unsupported_cycle"], [])
        changed = self.advance(active, dict(y, state="withdrawn", version=2))
        self.assertEqual(changed["issues"]["r@1"][1], [None, None, "stale"])
        self.assertEqual(changed["status"]["q"], "pending")
        restored = self.advance(changed, dict(y, version=3))
        self.assertEqual(restored["status"]["r"], "unsupported")
        revised = self.advance(restored, dict(r, version=2, support=[["x@1", "x@1", "y@3"]]),
                               offer("s", version=2, support=[["r@2"]]))
        self.assertEqual(revised["backward"]["q"][0]["selected"], ["r@2", "s@2"])

    def test_pinned_use_cannot_silently_switch_nested_derivation(self):
        request = example()
        r, q = request["records"]
        a, b = offer("a", "c", "c"), offer("b", "c", "c")
        s = offer("s", support=[["a@1"], ["b@1"]])
        request["records"].extend([a, b, s])
        original = run(request)
        solution = original["backward"]["q"][0]
        route = q["routes"][0]
        route.update(selected=solution["selected"], proofs=solution["proofs"])
        q["checkpoint"] = key("local occurrence")
        q["routes"].append(dict(variables={}, bindings={}, needs=[["R", "a", "b"]]))
        pinned = run(request)
        self.assertEqual([x["residual"] for x in pinned["backward"]["q"]], [[], []])
        after = self.advance(pinned, dict(a, state="held", version=2))
        self.assertEqual(after["status"]["s"], "available")
        self.assertEqual(after["support"]["s@1"]["route"], 1)
        surviving, reopened = after["backward"]["q"]
        self.assertEqual(surviving["selected"], ["r@1"])
        self.assertEqual(reopened["reasons"], ["changed-support"])
        self.assertEqual(reopened["residual"], [["R", "b", "c"]])
        removed, = after["delta"]["reopen"]
        self.assertEqual((removed["route"], removed["supplier"]), (0, "s@1"))
        self.assertEqual(after["delta"]["wake"], [])

    def test_held_supplier_and_recipient_never_wake(self):
        request = example()
        r, q = request["records"]
        request["records"].extend([offer("held", state="held"), offer("lost", state="withdrawn")])
        q["routes"][0]["selected"] = ["r@1", "held@1"]
        active = run(request)
        self.assertEqual(active["backward"]["q"][0]["reasons"], ["held"])
        self.assertEqual(active["priorities"], [])
        hidden = self.advance(active, dict(q, state="held", version=2))
        self.assertEqual(hidden["backward"], {"q": []})
        self.assertEqual(hidden["forward"], {"r": [], "held": [], "lost": []})
        stale = self.advance(hidden, dict(q, version=3), offer("held", version=2))
        self.assertEqual(stale["backward"]["q"][0]["reasons"], ["stale"])

    def test_priority_counts_recipients_not_routes_or_clones(self):
        request = example()
        r, q = request["records"]
        route = q["routes"][0]
        route.update(validation=1, repair=[2, 3])
        q["routes"].append(deepcopy(route))
        clone = dict(q, id="clone")
        distant = dict(q, id="distant", recipient="lab2")
        direct = dict(variables={}, bindings={}, needs=[r["claim"]], validation=2)
        distant["routes"] = [route, direct]
        tiny = dict(q, id="tiny", recipient="lab3", cost=1,
                    routes=[dict(variables={}, bindings={}, needs=[["R", "c", "c"]])])
        request["records"].extend([clone, distant, tiny])
        result = run(request)
        high, low = result["priorities"]
        self.assertEqual(high["questions"], ["clone@1", "distant@1", "q@1"])
        self.assertEqual(high["recipients"], {"lab": 8, "lab2": 1})
        self.assertEqual(high["net"], 8 + 1 - 3)
        self.assertEqual(low["net"], 0)
        self.assertEqual(result["explore"], low["id"])

    def test_joint_unbound_obligations_are_local(self):
        request = example()
        q = request["records"].pop()
        request["records"] = [q, dict(q, id="x", recipient="lab2")]
        result = run(request)
        self.assertEqual(len(result["priorities"]), 2)
        for work in result["priorities"]:
            self.assertEqual(len(work["recipients"]), 1)
            self.assertEqual(work["residual"], q["routes"][0]["needs"])

    def test_resume_cannot_roll_back_rewrite_or_rebind(self):
        prior = run(example())
        r = prior["snapshot"]["records"][0]
        newer = self.advance(prior, dict(r, state="withdrawn", version=2))
        altered = deepcopy(resume(newer))
        altered["snapshot"]["records"][0]["pins"]["policy"] = key("changed")
        for case in [altered, dict(resume(prior), expected=newer["head"]), resume(newer, r),
                     resume(prior, dict(r, cost=99)), resume(prior, dict(offer("q"), version=2))]:
            with self.assertRaisesRegex(ValueError, "Retry"):
                run(case)

    def test_result_owns_no_input_or_cross_view_aliases(self):
        request = example()
        original = deepcopy(request)
        result = run(request)
        result["priorities"][0]["residual"][0][1] = "changed"
        result["backward"]["q"][0]["bindings"]["?x"] = "changed"
        self.assertEqual(result["snapshot"], original)
        self.assertEqual(result["backward"]["q"][0]["residual"], [["R", "b", "c"]])
        result["snapshot"]["records"].clear()
        self.assertEqual(request, original)

    def test_malformed_requests_fail_closed_at_source(self):
        ordinary = example()
        r, q = ordinary["records"]
        route = q["routes"][0]
        wrong = [
            None, dict(ordinary, schema=0), dict(ordinary, grants_reuse=True),
            dict(ordinary, signature={"R": []}), dict(ordinary, records=[dict(r, version=True)]),
            dict(ordinary, records=[dict(r, support=[["r"]])]),
            dict(ordinary, records=[dict(r, claim=["R", "a", ["R", "b", "c"]])]),
            dict(ordinary, records=[dict(r, claim=["R", "a", "?x"])]),
            dict(ordinary, records=[dict(r, claim="a")]), dict(ordinary, records=[dict(r, id="r@1")]),
            dict(ordinary, records=[dict(r, pins=dict(r["pins"], policy=0))]),
            dict(ordinary, records=[dict(r, state="checked")]), dict(ordinary, records=[dict(q, routes=[])]),
        ]
        for difference in [dict(variables={"?x": "Prop"}), dict(variables={"?x": "unknown"}),
                           dict(bindings={"?x": ["R", "a", "b"]}), dict(bindings={"?x": "?x"}),
                           dict(needs=[["?x", "a"]]), dict(needs=[["a"]]), dict(needs=["a"]),
                           dict(selected=["r@1"]), dict(proofs=[None, None]), dict(repair=[1, False]),
                           dict(validation=-1), dict(needs=[[[1], "a"]])]:
            wrong.append(dict(ordinary, records=[dict(q, routes=[dict(route, **difference)])]))
        for i, case in enumerate(wrong):
            with self.subTest(case=i), self.assertRaisesRegex(ValueError, "Retry"):
                run(case)

    def test_shared_premise_preserves_remaining_joint_work_and_costs(self):
        request = example()
        _, q = request["records"]
        request["signature"].update(P=["Prop"], Q=["Prop"], S=["Prop"])
        first = dict(variables={}, bindings={}, needs=["P", "Q"], repair=[3, 2])
        second = dict(first, needs=["P", "S"], repair=[3, 4])
        q.update(routes=[first, second])
        request["records"] = [q, dict(q, id="other", recipient="other", routes=[second])]
        result = run(request)
        common, = [p for p in result["premises"] if p["residual"] == ["P"]]
        self.assertEqual(set(common["links"]), {joint["id"] for joint in result["priorities"]})
        self.assertEqual(common["net"], (10 - 2) + (10 - 4) - 3)
        answer = self.advance(result, offer("p", claim="P"))
        self.assertEqual(answer["forward"]["p"], ["other", "q"])
        self.assertEqual([answer["status"][k] for k in ("other", "q")], ["pending", "pending"])
        self.assertCountEqual([a["residual"] for a in answer["backward"]["q"]], [["Q"], ["S"]])

    def test_unbound_witness_and_changed_signature_remain_open(self):
        request = example()
        r, q = request["records"]
        route = q["routes"][0]
        route.update(needs=[r["claim"]])
        row, = run(request)["backward"]["q"]
        self.assertFalse(row["ready"])
        self.assertEqual(row["unbound"], {"?x": "Obj"})
        route.update(bindings={"?x": "a"}, selected=row["selected"], proofs=row["proofs"])
        self.assertTrue(run(request)["backward"]["q"][0]["ready"])
        request["signature"]["d"] = ["Obj"]
        changed = run(request)["backward"]["q"][0]
        self.assertEqual(changed["reasons"], ["changed-support"])
        self.assertFalse(changed["ready"])

    def test_resource_exhaustion_never_becomes_a_negative_result(self):
        request = example()
        _, q = request["records"]
        q["routes"][0].update(variables={}, needs=[["R", "a", "b"]] * 16)
        request["records"] = [offer(str(i)) for i in range(1000)]
        request["records"].extend(dict(q, id=f"q{i}") for i in range(7))
        with self.assertRaisesRegex(ValueError, "100000 candidate checks"):
            run(request)

    def test_reordering_independent_records_preserves_all_proposals(self):
        request = example()
        request["records"].extend([offer("x", support=[["r@1"]]), offer("y", support=[["x@1"]])])
        current = run(request)
        other = run(dict(request, records=list(reversed(request["records"]))))
        for field in current.keys() - {"snapshot", "head"}:
            self.assertEqual(other[field], current[field], field)

    def test_dominated_duplicate_cannot_reverse_either_ranking(self):
        request = example()
        q = request["records"][1]
        better = dict(variables={}, bindings={}, needs=[["R", "b", "c"]], repair=[1])
        other = dict(better, needs=[["R", "c", "c"]], repair=[2])
        q["routes"] = [better, other]
        baseline = run(request)
        q["routes"].append(dict(better, validation=30, repair=[1000]))
        extra = run(request)
        self.assertEqual(len(extra["backward"]["q"]), 3)
        for field in ("priorities", "premises"):
            self.assertEqual(extra[field], baseline[field])
            self.assertEqual([task["net"] for task in extra[field]], [1, -1])

    def test_only_contributing_repairs_are_charged(self):
        request = example()
        q = request["records"][1]
        base = dict(variables={}, bindings={}, needs=[["R", "b", "c"]], repair=[2])
        q.update(routes=[base, dict(base, repair=[8], validation=1)])
        request["records"] += [
            dict(q, id="same", routes=[dict(base, repair=[8], validation=1)]),
            dict(q, id="cheap", recipient="other", cost=7, routes=[dict(base, repair=[3])]),
            dict(q, id="expensive", recipient="distant", cost=1, routes=[dict(base, repair=[40])]),
            dict(q, id="unhelpful", recipient="empty", cost=0, routes=[base]),
        ]
        result = run(request)
        for field in ("priorities", "premises"):
            task, = result[field]
            self.assertEqual(task["questions"], ["cheap@1", "q@1"])
            self.assertEqual(task["recipients"], {"lab": 10, "other": 7})
            self.assertEqual((task["repair"], task["net"]), (3, 14))
