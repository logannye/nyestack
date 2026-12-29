"""Exercise ranked obligations and learned suggestions through the local, pinned CLI."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_frontier import SCRIPTS, structural_tools

COMMAND = [sys.executable, "-IB", SCRIPTS / "investigate.py"]


def identity(label):
    return sha256(json.dumps(label, separators=(",", ":")).encode()).hexdigest()


def current(doc):
    return doc["view"]["current"]


class Investigation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before, cls.after = [
            json.loads(subprocess.check_output([*COMMAND, "example", *options], timeout=20))
            for options in ([], ["--later"])]

    def setUp(self):
        structural_tools(self)
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.old, self.new = deepcopy((self.before, self.after))

    def query(self, action, doc, *args, prior=None, refuse=None, stale=None):
        command = [*COMMAND, action, *args]
        for value, name, flag in [(doc, "input", "pin"), (prior, "prior", "prior-pin")]:
            if value is not None:
                file = self.root / name
                data = json.dumps(value).encode()
                file.write_bytes(data + (b"\n" if name == stale else b""))
                command.extend(["--" + name, file, "--" + flag, sha256(data).hexdigest()])
        result = subprocess.run(command, capture_output=True, text=True, timeout=20)
        if refuse:
            self.assertEqual(result.returncode, 2)
            self.assertIn(refuse, result.stderr)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["schema"], "nyestack.investigation/1")
        self.assertEqual(report["provider"], doc["view"]["provider"])
        self.assertEqual((report["state"], report["authority"]), ("proposal", "none"))
        self.assertIn("verify-contracts", report["required"])
        self.assertEqual(report["input"], sha256((self.root / "input").read_bytes()).hexdigest())
        if prior is not None:
            self.assertEqual(report["prior"], sha256((self.root / "prior").read_bytes()).hexdigest())
        return report

    def test_rank_distinct_requests_and_retain_ordered_occurrences(self):
        first = self.query("queue", self.new, "--limit", "3")
        second = self.query("queue", self.new, "--offset", str(first["next_offset"]))
        rows = first["items"] + second["items"]
        self.assertEqual(len({r["group"] for r in rows}), first["total"])
        self.assertEqual(len(rows), 7)
        self.assertEqual([r["eligible"] for r in rows], [2, 2, 2, 2, 1, 1, 1])
        target = next(r for r in rows if r["goal"] == identity([2, [3, [1]]]))
        self.assertEqual((target["requests"], target["slots"], target["direct"]), (2, 3, 1))
        details = self.query("group", self.new, "--group", target["group"])
        self.assertCountEqual([(p["external"], p["position"]) for p in details["items"]],
                              [(identity("probe"), 0), (identity("probe"), 1), (identity("premise"), None)])
        current(self.new)["clients"][2]["budget"] = 1
        limited = self.query("queue", self.new, "--limit", "12")
        self.assertEqual(next(r["eligible"] for r in limited["items"] if r["group"] == target["group"]), 1)

    def test_chain_requires_a_matching_context_and_retains_both_routes(self):
        # Add a second hop from premise to end, both still missing evidence.
        now = current(self.new)
        method = deepcopy(now["methods"][1])
        method["body"].update(version=identity("middle"), record=identity("new record"),
                              conclusion=[2, dict(variable=0, sort=0)])
        now["methods"].append(method)
        end = dict(now["clients"][-1], external=identity("end"), goal=[6, [3, [1]]])
        now["clients"].append(end)
        self.new["questions"][end["external"]] = dict(self.new["questions"][identity("premise")], domains=["end"])
        client = ["--client", identity("probe")]
        offers = self.query("chain", self.new, *client)
        self.assertCountEqual([(r["method"], r["reason"]) for r in offers["routes"]],
                              [(identity("left"), "premises"), (identity("right"), "premises"),
                               (identity("middle"), "shape-or-shared-witness")])
        choice = [*client, "--method", identity("left")]
        route = self.query("chain", self.new, *choice)["route"]
        self.assertFalse(route["ready"])
        self.assertEqual([(r["position"], r["live"], r["matching_requests"]) for r in route["ports"]],
                         [(0, False, [identity("premise")]), (1, False, [identity("premise")])])
        second = self.query("chain", self.new, "--client", route["ports"][0]["matching_requests"][0],
                            "--method", identity("middle"))
        self.assertEqual(second["goal"], route["ports"][0]["goal"])
        self.assertEqual(second["route"]["ports"][0]["matching_requests"], [identity("end")])
        self.assertFalse(second["route"]["ready"])
        self.new["questions"][identity("premise")]["answer_type"] = identity("construction")
        route = self.query("chain", self.new, *choice)["route"]
        self.assertEqual([r["matching_requests"] for r in route["ports"]], [[], []])

    def reuse(self, pattern, label="probe", refuse=None):
        return self.query("reuse", self.new, "--client", identity(label), "--pattern", pattern,
                          prior=self.old, refuse=refuse)

    def test_recover_repeated_binding_and_reject_neighbor(self):
        pattern = self.query("discover", self.old)["items"][0]["pattern"]
        inspected = self.query("pattern", self.old, "--pattern", pattern)
        self.assertEqual(inspected["reason"], "requires-proof")
        self.assertEqual(len(inspected["recovery"]), 2)
        self.assertEqual(len(inspected["rule"]["ports"]), 2)
        self.query("pattern", self.new, "--pattern", pattern, refuse="pattern:")
        report = self.reuse(pattern)
        self.assertEqual((report["recovery_count"], report["reason"]), (2, "requires-proof"))
        self.assertFalse(report["already_requested"] or report["repeats_goal"])
        self.assertEqual(report["proposed_ports"], [[2, [3, [1]]], [2, [3, [1]]]])
        self.assertEqual(report["matching_instances"], [
            {"method": identity("left"), "reason": "premises", "required": report["required"]}])
        self.assertTrue(self.reuse(pattern, "words")["repeats_goal"])
        neighbor = self.reuse(pattern, "neighbor")
        self.assertEqual(neighbor["reason"], "shape-or-shared-witness")
        self.assertNotIn("proposed_ports", neighbor)
        current(self.new)["clients"][2]["profile"]["units"] = identity("other units")
        mismatch = self.reuse(pattern)
        self.assertEqual(mismatch["reason"], "different-receiver-contract")
        self.assertNotIn("proposed_ports", mismatch)

    def test_rival_with_different_premises_blocks_inference_from_goal_alone(self):
        rows = current(self.old)["evidence"]
        rival = deepcopy(rows[2])
        rival["body"].update(version=identity("rival"), answer=identity("other"), origin=identity("independent"),
                             earlier=[identity("second")] * 2)
        rows.append(rival)
        report = self.query("discover", self.old)
        self.assertEqual(report["items"], [])
        self.assertEqual(report["skipped_rows"], {"extra-bindings": 3})

    def test_recover_two_variables_in_reverse_order(self):
        # Learn F(x,y) from ordered inputs G(y), G(x). A one-variable shortcut fails here.
        for doc in (self.old, self.new):
            rows = current(doc)["evidence"]
            rows[2], rows[3] = rows[3], rows[2]
            pairs = (("second", "first"), ("first", "second"))
            for i, case in enumerate(rows[3:]):
                case["body"]["goal"] = [4, [i], [1 - i]]
                case["body"]["earlier"] = [identity(v) for v in pairs[i]]
        pattern = self.query("discover", self.old)["items"][0]["pattern"]
        current(self.new)["clients"][2]["goal"] = [4, [3, [1]], [0]]
        result = self.reuse(pattern)
        self.assertEqual(result["proposed_ports"], [[2, [0]], [2, [3, [1]]]])
        self.assertEqual(result["matching_instances"], [])

    def test_match_preserves_additional_method_requirements(self):
        for doc in (self.old, self.new):
            current(doc)["methods"][0]["body"]["guide"] = "check-refinement"
        answer = self.reuse(self.query("discover", self.old)["items"][0]["pattern"])
        offer, = answer["matching_instances"]
        self.assertNotIn("check-refinement", answer["required"])
        self.assertIn("check-refinement", offer["required"])
        choices = self.query("chain", self.new, "--client", identity("probe"))
        self.assertIn(offer, choices["routes"])

    def test_reordering_independent_proofs_does_not_reopen_a_port(self):
        after = deepcopy(self.old)
        now = current(after)
        now.update({k: current(self.new)[k] for k in ("epoch", "at", "head", "acquisition")})
        now["evidence"][:2] = reversed(now["evidence"][:2])
        result = self.query("changes", after, prior=self.old)
        self.assertEqual(result["changed"], [])
        self.assertEqual(result["recheck"], sorted(after["questions"]))
        now["evidence"][1]["body"]["state"] = "withdrawn"
        changed = self.query("changes", after, prior=self.old)["changed"]
        self.assertEqual(len(changed), 2)
        for row in changed:
            self.assertIn("ports", row["fields"])

    def test_withdraw_dependent_example_and_require_fresh_reinstatement(self):
        pattern = self.query("discover", self.old)["items"][0]["pattern"]
        current(self.new)["evidence"][0]["body"]["state"] = "withdrawn"
        self.reuse(pattern, refuse="examples:")
        change = self.query("changes", self.new, prior=self.old)
        existing = [(c["client"], c["method"]) for c in change["changed"] if c["client"] in self.old["questions"]]
        self.assertCountEqual(existing, [(k, identity("left")) for k in self.old["questions"]])
        route = self.query("chain", self.new, "--client", identity("words"), "--method", identity("left"))["route"]
        slot = route["ports"][0]
        self.assertEqual((slot["selected"], slot["state"]), (identity("first"), "reopen"))
        self.assertEqual(slot["alternatives"], [identity("spare")])
        restored = deepcopy(self.new)
        now = current(restored)
        now.update(epoch=3, at=3, head=identity("third"), acquisition=identity("new receipt"))
        first = now["evidence"][0]["body"]
        first["state"] = "usable"
        self.query("changes", restored, prior=self.new, refuse="version:")
        first["version"] = identity("reissued")
        case = now["evidence"][2]["body"]
        case.update(earlier=[first["version"]] * 2, version=identity("rechecked"))
        self.query("changes", restored, prior=self.new)
        self.assertEqual(self.query("discover", restored)["total"], 1)

    def test_reject_stale_bytes_duplicates_cycles_and_version_drift(self):
        self.query("queue", self.old, "--pin", "0" * 64, refuse="NYE-INPUT-001")
        self.query("queue", self.old, stale="input", refuse="input:")
        self.query("changes", self.new, prior=self.old, stale="prior", refuse="input:")
        rows = current(self.new)["evidence"]
        rows.append(rows[0])
        self.query("discover", self.new, refuse="duplicate versions")
        rows.pop()
        rows[0]["body"]["earlier"] = [rows[0]["body"]["version"]]
        self.query("queue", self.new, refuse="dependency strictly before")
        rows[0]["body"].update(earlier=[], answer=identity("other"))
        self.query("changes", self.new, prior=self.old, refuse="version:")


if __name__ == "__main__":
    unittest.main()
