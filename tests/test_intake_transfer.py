"""Cross-domain selection, waiting witnesses and supplier correction on the installed interface."""

from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "skills/engineering-mode/scripts"
sys.path.insert(0, str(S))
import intake
import intake_records as records
import intake_replay as replay
import intake_transfer as transfer
from engine_io import encode, key
from proof_catalog import Library


def public(*args, previous=None, error=False):
    result = subprocess.run([sys.executable, "-IB", S / "intake.py", *args],
                            input=encode(previous) if previous is not None else b"",
                            capture_output=True, timeout=120)
    if error:
        if result.returncode != 2 or result.stdout or b"NYE-INTAKE-" not in result.stderr:
            raise AssertionError(result)
        return
    if result.returncode:
        raise AssertionError(result.stderr)
    reply = json.loads(result.stdout)
    if reply["authority"] != "none":
        raise AssertionError("A lookup cannot authorize use.")
    return reply


class Receiving(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = Library()
        cls.index = records.Index(cls.lib)
        cls.rows = transfer.validate(cls.lib, cls.index)

    def test_every_route_and_shared_witness(self):
        for label, route in self.index.routes.items():
            for proof in route["proofs"]:
                spec = transfer.describe(self.index, self.rows, label, proof)
                self.assertEqual(spec["shape"], self.index.exports[proof]["shape"])
                self.assertIn(self.index.origins[proof], spec["imports"])
                for i, slot in enumerate(spec["arguments"]):
                    self.assertTrue(all(0 <= n < i for n in slot["depends"]))
        with self.assertRaisesRegex(ValueError, "--via"):
            transfer.describe(self.index, self.rows, "trace-alternatives")
        spec = transfer.describe(self.index, self.rows, "binary-recovery")
        guard = spec["arguments"][10]
        self.assertEqual(guard["name"], "support")
        self.assertEqual(guard["depends"].count(8), 2)
        self.assertIn("model false", guard["type"])
        self.assertIn("model true", guard["type"])

    def test_candidates_need_all_constraints(self):
        exact = public("match", "--observation", "choice", "--variance", "equivalence")
        self.assertIn("branching", [x["route"] for x in exact["items"]])
        self.assertNotIn("branch-flag", [x["route"] for x in exact["items"]])
        common = public("match", "--observation", "order", "--witness", "two-arrows")
        self.assertEqual({x["route"] for x in common["items"]}, {"ordered-observation", "process-observation"})
        item = public("match", "--shape", self.rows["binary-recovery"]["shape"])["items"][0]
        self.assertEqual(item["route"], "binary-recovery")
        for flag, wrong in (("units", "bits"), ("witness", "pairwise"), ("variance", "reverse")):
            args = intake.parser().parse_args(["match", "--shape", item["shape"], "--" + flag, wrong])
            self.assertFalse(transfer.select(self.index, self.rows, args)[1])
        avail = public("match", "--shape", item["shape"], "--available", "IntakeRecovery")["items"]
        self.assertEqual(avail[0]["additional_modules"], 0)
        public("match", "--shape", "prefix", error=True)

    def test_checkpoint_roundtrip(self):
        context = key(["binary PMF comparison", "same finite channel", 0])
        args = ["handoff", "binary-recovery", "--context", context]
        start = public(*args)
        spec = public("contract", "binary-recovery")
        for field in ("authority", "provider", "schema", "scope"):
            spec.pop(field)
        values = start["checkpoint"]
        slots = []
        for i in [*range(10), 11]:
            row = transfer.handoff(self.index, spec, context, [], values)
            gap = next(g for g in row["gaps"] if g["slot"] == i)
            artifact = key([i, gap["name"]])
            entry = f"{i}={gap['ticket']}:{artifact}"
            slots.append(entry)
            values = transfer.handoff(self.index, spec, context, [entry], values)["checkpoint"]
        end = public(*args, "--resume", previous=values)
        self.assertEqual(end["checkpoint"], values)
        self.assertEqual(end["state"], "premises-open")
        self.assertEqual([g["name"] for g in end["gaps"]], ["support"])
        last = "10=" + end["gaps"][0]["ticket"] + ":" + key(["proposed"])
        filled = public(*args, "--resume", "--bind", last, previous=values)
        self.assertEqual(filled["state"], "typed-application-required")
        self.assertFalse(filled["gaps"])
        public(*args[:-1], key(["a different channel"]), "--resume", previous=values, error=True)
        public(*args, "--bind", last, error=True)
        public(*args, "--resume", "--bind", slots[0], previous=values, error=True)
        swapped = deepcopy(values)
        swapped["bindings"][8] = slots[8].split(":")[0] + ":" + key(["different model"])
        swapped["state"] = key([swapped["identity"], swapped["bindings"]])
        public(*args, "--resume", previous=swapped, error=True)
        with self.assertRaises(ValueError):
            transfer.resume(io.BytesIO(b'{"state":"a","state":"b"}'))
        with self.assertRaises(ValueError):
            transfer.resume(io.BytesIO(b" " * (transfer.LIMIT + 1)))

    def test_indirect_witnesses_are_contextual(self):
        spec = transfer.describe(self.index, self.rows, "serial-error")
        context = key("serial application")

        def instantiate(domain):
            stage = transfer.handoff(self.index, spec, context, [])
            for slot, source in ((0, domain), (1, "Nat"), (5, "fun _ => 0"), (9, "Set.univ"), (12, "default")):
                gap = next(g for g in stage["gaps"] if g["slot"] == slot)
                binding = f"{slot}={gap['ticket']}:{key(source)}"
                stage = transfer.handoff(self.index, spec, context, [binding], stage["checkpoint"])
            proof = next(g for g in stage["gaps"] if g["slot"] == 13)
            self.assertNotIn(0, proof["depends"])
            return stage["checkpoint"], "13=" + proof["ticket"] + ":" + key("Set.mem_univ _")

        before, old = instantiate("Nat")
        after, new = instantiate("Bool")
        self.assertNotEqual(old, new)
        transfer.handoff(self.index, spec, context, [old], before)
        transfer.handoff(self.index, spec, context, [new], after)
        with self.assertRaisesRegex(ValueError, "bindings/13"):
            transfer.handoff(self.index, spec, context, [old], after)

    def test_actual_alternatives_and_module_withdrawal(self):
        prefix = "NyeStack.Intake.EventCover."
        direct = prefix + "traces"
        second = prefix + "wordsViaBranching"

        def branch(*args):
            cmd = intake.parser().parse_args(["frontier", "--route", "trace-alternatives", *args])
            return next(x for x in intake.frontier(self.index, cmd)["items"] if x["route"] == "trace-alternatives")

        self.assertEqual(branch("--withdraw", direct)["remaining"], [second])
        self.assertEqual(branch("--withdraw", second)["remaining"], [direct])
        self.assertEqual(branch("--withdraw", direct, "--withdraw", second)["state"], "held")
        self.assertEqual(branch("--withdraw", prefix + "forward")["state"], "held")
        self.assertEqual(branch("--withdraw", direct, "--restore", direct)["remaining"], sorted([second, direct]))
        data = public("frontier", "--withdraw-module", "IntakeObservation", "--limit", "25")
        self.assertTrue({"IntakeRisk", "IntakeStopped", "IntakeBranching"} <= set(data["blocked_receivers"]))
        self.assertNotIn("IntakeTraces", data["blocked_receivers"])
        data = public("frontier", "--withdraw-module", "IntakeObservation", "--restore-module", "IntakeObservation")
        self.assertEqual(data["blocked_receivers"], [])
        public("frontier", "--restore-module", "IntakeObservation", error=True)

    def test_port_reversal_and_dependency_order(self):
        ports = self.index.policy["ports"]
        for name, edits in ports.items():
            lines = []
            for line, old, _ in edits:
                lines.extend([""] * (line - 1 - len(lines)))
                lines.extend(old)
            original = "\n".join(lines).encode()
            self.assertNotEqual(records.migrate(original, name, edits), original)
            with self.assertRaisesRegex(ValueError, f"{name}:"):
                records.migrate(b"changed\n" + original, name, edits)
        raw = b"module\n/- note /- sub -/ -/\npublic import\n  A.B\nimport C -- d\nimport C\n\n#check Foo\n"
        self.assertEqual(records.import_lines(raw), ["A.B", "C", "C"])
        target = replay.sha(b"replaying A\n")
        self.assertEqual(replay.kernel_line("A", b"replaying A.B\nreplaying A\n", {"A", "A.B"}), target)
        for invalid in (b"replaying A.B\n", b"replaying A\nreplaying B\n", b"replaying A\nreplaying A\n"):
            with self.assertRaisesRegex(ValueError, "NYE-INTAKE-02"):
                replay.kernel_line("A", invalid, {"A", "A.B", "B"})

    def test_graph_isolates_blocked_consumers(self):
        graph = {"one": [], "two": ["one"], "blocked": ["bad"], "bad": [], "join": ["two", "blocked"]}

        def check(name):
            if name == "bad":
                raise ValueError("anticipated failure")
            return name

        for jobs in (1, 3):
            outputs, errors, blocked = replay.run_graph(graph, jobs, check)
            self.assertEqual(set(outputs), {"one", "two"})
            self.assertEqual(set(errors), {"bad"})
            self.assertEqual(blocked, {"blocked", "join"})


if __name__ == "__main__":
    unittest.main()
