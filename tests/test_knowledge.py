"""Drive two independent command processes against real immutable evidence and an append-only ledger."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/engineering-mode/scripts/knowledge.py"
API = run_path(str(SCRIPT))
EX = ROOT / "examples/verification/knowledge"


def write(path, value):
    path.write_bytes(json.dumps(value, separators=(",", ":")).encode())
    return sha256(path.read_bytes()).hexdigest()


class Knowledge(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.store = self.root / "one"
        self.file = self.root / "policy"
        self.policy = json.loads((EX / "policy.json").read_bytes())
        self.config("init")

    def cli(self, op, *args, fail=None, store=None):
        flags = ["--store", store or self.store]
        if op in ("configure", "use", "admit", "backup", "withdraw"):
            flags.extend(["--expect", self.tip])
        p = subprocess.run([sys.executable, "-IB", SCRIPT, op, *flags, *args], capture_output=True,
                           cwd=self.root, text=True, timeout=20)
        if fail:
            self.assertEqual(p.returncode, 2, p.stdout)
            self.assertFalse(p.stdout)
            self.assertNotIn("Traceback", p.stderr)
            self.assertIn(fail, p.stderr)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)
        self.tip = result["token"]
        self.policy_id = result["policy"]
        return result

    def config(self, action="configure", **kwargs):
        return self.cli(action, "--policy", self.file, "--expect-policy", write(self.file, self.policy), **kwargs)

    def admit(self, run="initial", goal="strict", path=EX / "witness.json", **kwargs):
        return self.cli("admit", "--goal", goal, "--route", "direct", "--task", "first-task",
                        "--run", run, "--file", f"witness={path}", **kwargs)

    def request(self, entry, name="use-one", purpose="refutation", generation=1, **kwargs):
        path = self.root / "request.json"
        value = {"version": 1, "request": name, "goal": "strict", "task": "new-task", "claim": entry["claim"],
                 "purpose": purpose, "target": "project:reader", "stage": "review", "generation": generation,
                 "plan_sha256": "f" * 64, "policy": self.policy_id}
        return self.cli("use", "--request", path, "--expect-request", write(path, value), **kwargs)

    def test_bad_configuration_cannot_retire_a_working_policy(self):
        original = deepcopy(self.policy)
        current = self.policy_id
        for goal, override, reason in (
                ("single", {"pins": {}}, "pin the reviewed target"),
                ("strict", {"params": {"variant": "inclusive"}}, "strict-boundary"),
                ("batch", {"params": {"declaration": []}}, "printable")):
            self.policy = deepcopy(original)
            self.policy["goals"][goal]["routes"]["direct"].update(override)
            self.config(fail=reason)
            self.assertEqual(self.cli("status")["policy"], current)

    def test_counterexample_replay_invalid_lookup_restrictions_and_cas(self):
        initial = self.tip
        first = self.admit()
        ref = first["evidence"]
        self.admit(fail="already observed")
        self.request(first, purpose="premise", fail="counterexample supports only")
        self.request(first, purpose="execute", fail="NYE-USE-01")
        self.cli("admit", "--goal", "strict", "--route", "direct", "--task", "consumer",
                 "--run", "read", "--blob", "witness=" + "1" * 64, fail="missing or inaccessible")
        self.cli("replay", "--evidence", "e" * 64, fail="unknown evidence")
        self.tip = initial
        self.request(first, fail="stale controller token")
        self.cli("status")
        self.assertEqual(self.cli("find", "--text", "Strict", "--goal", "strict")["matches"][0]["match"], "exact")
        self.assertEqual(self.cli("find", "--units", "requests")["matches"][0]["match"], "translation-required")
        self.assertEqual(self.cli("find", "--goal", "batch")["matches"][0]["match"], "incompatible")
        self.assertEqual(self.cli("replay", "--evidence", ref)["checked"], [ref])
        one = self.request(first)
        self.request(first, fail="already recorded")
        two = self.request(first, name="second", generation=2)
        self.assertNotEqual(one["use"], two["use"])
        self.request(first, name="retired", fail="retired generation")
        records = self.cli("history")["decisions"]
        self.assertTrue(records[0]["superseded"] and not records[1]["superseded"])
        self.assertTrue(all(e["historical_only"] for e in records))
        self.assertEqual(one["record"]["support"], [ref])

    def test_planner_queries_only_the_explicit_goal_without_promoting_it(self):
        item = self.admit()
        output = subprocess.check_output([sys.executable, "-IB", SCRIPT.with_name("route.py"), "plan",
                                          "--query", "Check the reservation decision", "--store", self.store,
                                          "--goal", "strict", "--expect-policy", self.policy_id, "--json"], text=True)
        plan = json.loads(output)
        self.assertEqual(list(plan["premises"]), ["strict"])
        self.assertEqual(plan["premises"]["strict"][0]["evidence"], item["evidence"])
        self.assertEqual(plan["premises"]["strict"][0]["status"], "available-for-replay")
        self.assertEqual(self.cli("status")["decisions"], 0)

    def test_tamper_missing_artifact_unrelated_edits_and_exact_recovery(self):
        first = self.admit()
        self.request(first)
        before = self.cli("status")
        backup = self.cli("backup", "--directory", self.root / "copy")
        ref = first["evidence"]
        blob = self.store / "objects" / first["files"]["witness"]
        blob.write_text('{"free":1,"requested":1}')
        self.assertIn("modified bytes", self.cli("status")["open"][ref])
        self.request(first, name="wrong", fail="no current sufficient route")
        blob.unlink()
        self.cli("replay", "--evidence", ref, fail="missing or inaccessible")
        self.assertTrue(self.cli("history")["decisions"][0]["open_support"])
        new = self.root / "restored"
        options = ["--snapshot", self.root / "copy", "--expect-manifest", backup["manifest_sha256"]]
        self.cli("restore", *options, "--expect-tip", "9" * 64, store=new, fail="current history")
        actual = self.cli("restore", *options, "--expect-tip", backup["tip"], store=new)
        self.assertEqual(actual, before)
        self.store = new
        self.request(first, name="recovered")
        self.policy["goals"]["batch"]["claim"]["units"] = "cells"
        self.config(fail="pin the exact upstream proposition")
        edge = self.policy["goals"]["port"]["routes"]["direct"]["needs"]["batch"]
        edge["claim_sha256"] = API["C"]["claim_id"](self.policy["goals"]["batch"]["claim"])
        self.assertFalse(self.config()["open"])
        self.policy["goals"]["strict"]["claim"]["scope"] = "another domain"
        self.assertIn("claim changed", self.config()["open"][ref])
        self.assertEqual(self.cli("find")["matches"][0]["spec"], first["spec"])

    def test_negative_witness_and_premise_invalidation_with_alternatives(self):
        parent = self.admit()
        claim = parent["claim"]
        other = deepcopy(self.policy["goals"]["strict"])
        other["claim"]["statement"] = "Strict admission rejects the zero boundary under this scoped prerequisite."
        edge = {"claim_sha256": claim, "relation": "exact", "module": None}
        other["routes"]["direct"]["needs"]["strict"] = edge
        self.policy["goals"]["specific"] = other
        self.config()
        zero = self.root / "zero"
        write(zero, {"free": 0, "requested": 0})
        dependent = self.admit("dependent", "specific", zero)
        alt = self.admit("other-witness", path=zero)
        self.assertEqual(alt["claim"], claim)
        selector = "evidence:" + parent["evidence"]
        impact = self.cli("impact", "--selector", selector)
        self.assertEqual(impact["evidence"], sorted([parent["evidence"], dependent["evidence"]]))
        self.assertEqual(self.cli("withdraw", "--selector", selector, "--reason", "expired evidence")["alternatives"],
                         {"strict": [alt["evidence"]], "specific": []})
        self.cli("replay", "--evidence", dependent["evidence"], fail="withdrawn")
        self.assertEqual(self.request(alt)["record"]["evidence"], alt["evidence"])
        self.assertEqual(self.admit("recovered", "specific", zero)["using"], {"strict": alt["evidence"]})
        self.cli("withdraw", "--selector", "issuer:controller", "--reason", "retired")
        self.admit("expired", fail="withdrawn evidence")

    def test_conflicts_and_unchecked_cycles_stay_open(self):
        first = self.admit()
        second = deepcopy(self.policy["goals"]["strict"])
        second["claim"]["statement"] = "Incompatible candidate under review"
        self.policy["goals"]["other"] = second
        self.policy["conflicts"] = [["strict", "other"]]
        self.config()
        alt = self.admit("conflict", "other")
        self.assertIn("Contradictory", self.cli("explain", "--evidence", first["evidence"])["unresolved"][0])
        self.request(first, fail="no current sufficient route")
        self.cli("withdraw", "--selector", "evidence:" + alt["evidence"], "--reason", "independent review")
        self.request(first)
        self.policy["goals"]["strict"]["routes"]["direct"]["needs"]["strict"] = {
            "relation": "exact", "claim_sha256": first["claim"], "module": None}
        self.config(fail="circular dependence")
        self.assertEqual(len(self.cli("status")["claims"]), 5)

    def test_bad_proofs_and_invalid_encodings_never_create_negative_knowledge(self):
        demo = self.root / "attempt"
        for i, payload in enumerate(('{"free":1,"requested":0}', '{"free":true,"requested":1}',
                                     '{"free":2,"free":1,"requested":1}', '{"free":2.0,"requested":2}')):
            demo.write_text(payload)
            self.admit("bad" + str(i), path=demo, fail="NYE-USE-01")
        self.assertEqual(self.cli("status")["evidence"], 0)
        self.policy["version"] = True
        self.config(fail="policy version")
        self.policy["version"] = 1
        self.policy["goals"]["strict"]["routes"]["direct"]["method"] = "run-command"
        self.config(fail="registered method")
        self.store.chmod(0o755)
        self.cli("find", fail="private local directory")
        self.store.chmod(0o700)


if __name__ == "__main__":
    unittest.main()
