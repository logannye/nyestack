"""Join correctness, support drift and source ownership for the Lean adapter."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"))
import discovery_index as index
import discovery_transfer as transfer
from engine_io import key


class Transfer(unittest.TestCase):
    def test_wake_restart_alternative_and_withdraw(self):
        case = transfer.example()
        history = case["history"]
        stalled = index.run(history["snapshot"])
        self.assertEqual(stalled["status"]["q"], "pending")
        ready = index.run(history)
        self.assertEqual(ready["delta"]["wake"][0]["question"], "q@1")
        self.assertEqual(ready["delta"]["wake"][0]["supplier"], "s@1")
        self.assertEqual(ready["backward"], index.run(ready["snapshot"])["backward"])
        plan = transfer.plan(case)
        result = plan["proposal"]
        self.assertFalse(result["grants_reuse"])
        self.assertEqual(result["bindings"], {"?x": "b"})
        self.assertEqual([r["supplier"] for r in result["ports"]], ["r@1", "s@1"])
        self.assertEqual(result["request"]["owners"],
                         {"Journey.Path.left": "Journey", "continuePath": "Continuation"})
        self.assertIn("Journey.Place.middle", result["request"]["resume"][0])
        previous = history["records"][0]
        alternate = dict(previous, id="other")
        revoked = dict(previous, version=2, state="withdrawn")
        update = dict(schema=index.SCHEMA, snapshot=ready["snapshot"], expected=ready["head"],
                      records=[alternate, revoked])
        revised = index.run(update)
        self.assertEqual(revised["status"]["q"], "candidate")
        self.assertEqual(revised["delta"]["reopen"][0]["supplier"], "s@1")
        with self.assertRaisesRegex(ValueError, "route"):
            transfer.run(dict(case, history=update, head=revised["head"]))
        fresh = dict(case, history=update, head=revised["head"], route=key(revised["backward"]["q"][0]),
                     supplied={"r@1": case["supplied"]["r@1"], "other@1": case["supplied"]["s@1"]})
        new = transfer.plan(fresh)
        self.assertEqual(result["request"], new["proposal"]["request"])
        self.assertNotEqual(plan["approval"], new["approval"])
        with self.assertRaisesRegex(ValueError, "transfer"):
            transfer.apply(fresh, plan["approval"], None)

    def test_approval_and_aliasing(self):
        base = transfer.example()
        for k in ["route", "head", "recipient"]:
            with self.assertRaises(ValueError):
                transfer.run(dict(base, **{k: "stale"}))
        for k in ("question", "symbols", "decoder", "parameters"):
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                transfer.run(dict(base, link=dict(base["link"], **{k: None})))
        changed = deepcopy(base)
        changed["supplied"]["s@1"]["provider"]["source"] += "\n"
        with self.assertRaisesRegex(ValueError, "supplied"):
            transfer.run(changed)
        answer = transfer.run(base)
        frozen = deepcopy(answer)
        base["supplied"]["s@1"]["provider"]["source"] = "changed"
        self.assertEqual(answer, frozen)

    def test_shared_binding_does_not_survive_a_mismatch(self):
        case = transfer.example()
        case["history"]["records"][0]["claim"][1] = "c"
        fresh = index.run(case["history"])
        self.assertEqual(fresh["status"]["q"], "pending")
        with self.assertRaisesRegex(ValueError, "route"):
            transfer.run(dict(case, head=fresh["head"], route=key(fresh["backward"]["q"][0])))


if __name__ == "__main__":
    unittest.main()
