"""Saved searches, independently current grants and exact ordered receiving obligations."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"))
import discovery_index as index
import discovery_memory as memory
import discovery_search as search
import discovery_transfer as transfer
from engine_io import decode, encode, key


class Memory(unittest.TestCase):
    def setUp(self):
        self.data = memory.example()
        self.saved = self.data["memory"]
        self.dry = memory.run(self.data)
        self.live = {self.saved["recipient"]: self.dry["revision"]}

    def test_restart_is_only_a_proposal(self):
        restored = decode(encode(self.data), "fixture")
        self.assertEqual(memory.run(restored), self.dry)
        self.assertNotIn("request", self.dry)
        self.assertNotIn("plan", self.dry)
        proposal = memory.wake(restored, self.live.get)
        q = proposal["request"]
        self.assertFalse(proposal["approved"] or proposal["grants_reuse"])
        self.assertEqual([p["supplier"] for p in proposal["ports"]], ["r@1", "s@1"])
        self.assertEqual(q["resume"], ["intro h", *transfer.run(transfer.example())["request"]["resume"]])
        self.assertEqual(proposal["plan"], search.plan(q))
        self.assertNotEqual(proposal["plan"], search.plan(dict(q, resume=q["resume"][1:])))
        projection = proposal["projection"]
        self.assertEqual(projection["prior_cost"], 7)
        self.assertEqual(projection["goals"], self.saved["trace"]["events"][1]["goals"])
        self.assertEqual(projection["transcript"], key(self.saved["trace"]))
        restored["memory"]["trace"]["events"].clear()
        self.assertEqual(proposal, memory.wake(self.data, self.live.get))

    def test_rebuild_every_cut_and_change_supplier(self):
        right, = self.data["records"]
        first, second = self.data["supplied"].values()
        rows = [right, dict(right, version=2, state="withdrawn"), dict(right, id="t"),
                dict(right, version=3), dict(right, id="t", version=2, state="withdrawn")]
        base = self.saved["snapshot"]
        demand = self.dry["projection"]["task"]
        for i in range(len(rows) + 1):
            payload = dict(self.data, records=rows[:i], supplied={})
            dry = memory.run(payload)
            complete = index.run(dict(base, records=[*base["records"], demand, *rows[:i]]))
            self.assertEqual(dry["routes"], complete["backward"]["q"])
            self.assertEqual(dry["head"], complete["head"])
            self.assertEqual(dry["status"], "pending" if i in (0, 2) else "candidate")
            if i in (0, 2):
                self.assertEqual(dry["routes"][0]["residual"], [["R", "b", "c"]])
                with self.assertRaises(ValueError):
                    memory.wake(dict(payload, supplied=self.data["supplied"]), self.live.get)
                continue
            for route in dry["routes"]:
                selected = route["selected"][1]
                active = dict(payload, supplied={"r@1": first, selected: second})
                fresh = memory.run(active)
                accepted = memory.wake(active, {"q@1": fresh["revision"]}.get)
                self.assertEqual(accepted["ports"][1]["supplier"], selected)
                self.assertEqual(accepted["request"], memory.wake(self.data, self.live.get)["request"])
                if i != 1:
                    with self.assertRaisesRegex(ValueError, "revision"):
                        memory.wake(active, self.live.get)
        with self.assertRaisesRegex(ValueError, "version"):
            memory.run(dict(self.data, records=rows + [right]))

    def test_missing_revoked_forged_and_changing_authority(self):
        for lookup in (None, {}.get, lambda _: True, lambda _: self.data["expected"]):
            with self.assertRaises(ValueError):
                memory.wake(self.data, lookup)
        for claim in ("revision", "approved", "grants_reuse", "receipt"):
            with self.assertRaises(ValueError):
                memory.run(dict(self.data, **{claim: self.dry["revision"]}))

        def change(recipient):
            self.data["records"].clear()
            return self.live[recipient]

        with self.assertRaisesRegex(ValueError, "revision"):
            memory.wake(self.data, change)

    def test_changed_context_cost_policy_and_family_need_new_review(self):
        for field in ("environment", "family", "structure", "problem", "role", "consumed", "context", "cost"):
            saved = deepcopy(self.saved)
            projection = saved["projection"]
            if field == "consumed":
                projection.update(consumed=[[0, 0]], lost=[])
            elif field == "cost":
                saved["trace"]["events"][1]["cost"] += 1
                saved["trace"]["total_cost"] += 1
            elif field == "context":
                saved["trace"]["events"][1]["goals"][0]["context"][0]["type"] = "False"
            else:
                projection[field] = "witness" if field == "role" else key("new")
            with self.assertRaisesRegex(ValueError, "expected"):
                memory.run(dict(self.data, memory=saved))
            changed = dict(self.data, memory=saved, expected=key(saved))
            self.assertEqual(memory.run(changed)["routes"], self.dry["routes"])
            with self.assertRaisesRegex(ValueError, "revision"):
                memory.wake(changed, self.live.get)

    def test_held_replaced_mismatched_or_circular(self):
        base = dict(self.data, supplied={})
        right, = self.data["records"]
        for update in (dict(state="held"), dict(claim=["R", "c", "c"]), dict(support=[["s@1"]]),
                       dict(pins=dict(right["pins"], policy=key("unlicensed")))):
            payload = dict(base, records=[dict(right, **update)])
            self.assertEqual(memory.run(payload)["status"], "pending")
            with self.assertRaises(ValueError):
                memory.wake(payload, self.live.get)
        replacement = dict(self.dry["projection"]["task"], version=2)
        changed = memory.run(dict(base, records=[right, replacement]))
        self.assertEqual((changed["status"], changed["routes"]), ("stale", []))
        self.data["supplied"]["s@1"]["provider"]["source"] += "\n"
        with self.assertRaisesRegex(ValueError, "supplied"):
            memory.run(self.data)

    def test_same_suppliers_different_order_needs_an_explicit_route(self):
        routes = self.saved["projection"]["task"]["routes"]
        routes.append(dict(routes[0], needs=list(reversed(routes[0]["needs"]))))
        payload = dict(self.data, expected=key(self.saved))
        with self.assertRaisesRegex(ValueError, "Pin route"):
            memory.run(payload)
        options = memory.run(dict(payload, supplied={}))["routes"]
        self.assertEqual([r["selected"] for r in options], [["r@1", "s@1"], ["s@1", "r@1"]])
        a, b = (memory.run(dict(payload, route=key(r))) for r in options)
        self.assertNotEqual(a["revision"], b["revision"])
        self.assertEqual([p["supplier"] for p in a["ports"]], ["r@1", "s@1"])
        with self.assertRaisesRegex(ValueError, "revision"):
            memory.wake(dict(payload, route=b["route"]), {"q@1": a["revision"]}.get)

    def test_closed_search_and_partial_mandatory_prefix(self):
        q, t = self.saved["question"], self.saved["trace"]
        args = self.saved["projection"], self.saved["snapshot"], self.saved["recipient"]
        closed = search.search(q, t["initial"], lambda _: dict(id=1, cost=1, goals=[]))
        with self.assertRaisesRegex(ValueError, "memory.trace"):
            memory.record(q, closed, 0, *args)
        forced = dict(q, resume=["intro h"])
        replies = iter([dict(cost=2, id=1, goals=t["events"][1]["goals"]), dict(cost=4, error="failed")])
        trace = search.search(forced, t["initial"], lambda _: next(replies))
        with self.assertRaisesRegex(ValueError, "memory.trace"):
            memory.record(forced, trace, 0, *args)
        memory1 = memory.record(forced, trace, 1, *args)
        payload = dict(self.data, memory=memory1, expected=key(memory1))
        active = memory.wake(payload, {"q@1": memory.run(payload)["revision"]}.get)
        self.assertEqual(active["request"]["resume"][0], "intro h")
        self.assertEqual(active["request"]["resume"].count("intro h"), 1)

    def test_shape_telescope_and_interpretation(self):
        for patch in (dict(at=True), dict(at=2), dict(solver=key("old")), dict(schema=None),
                      dict(trace=dict(self.saved["trace"], total_cost=100))):
            saved = dict(self.saved, **patch)
            with self.assertRaises(ValueError):
                memory.run(dict(self.data, memory=saved, expected=key(saved)))
        p = self.saved["projection"]
        for patch in (dict(consumed=[[0, 0]]), dict(lost=[]), dict(lost=[[0, False]]),
                      dict(interpretation=dict(p["interpretation"], symbols={})), dict(environment="wrong"),
                      dict(interpretation=dict(p["interpretation"], parameters=["?bad"]))):
            saved = dict(self.saved, projection=dict(p, **patch))
            with self.assertRaises(ValueError):
                memory.run(dict(self.data, memory=saved, expected=key(saved)))
        goals = self.saved["trace"]["events"][1]["goals"]
        goals.append(deepcopy(goals[0]))
        with self.assertRaisesRegex(ValueError, "Partition"):
            memory.run(dict(self.data, expected=key(self.saved)))
        p["consumed"].append([1, 0])
        outcome = memory.run(dict(self.data, expected=key(self.saved)))
        self.assertEqual(outcome["projection"]["goals"], goals)


if __name__ == "__main__":
    unittest.main()
