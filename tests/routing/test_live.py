"""Offline controller contract tests. No live API key, native model or network access required."""

from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SKILLS = Path(__file__).resolve().parents[2] / "skills"
if len(sys.argv) == 3 and sys.argv[1] == "--skills":
    SKILLS = Path(sys.argv[2]).resolve()
SCRIPT = SKILLS / "qualify-agent-workflows/scripts/live_trials.py"
API = run_path(str(SCRIPT))
CLIENTS = API["CLIENTS"]
BRIDGE = CLIENTS["API"]


class LiveSuite(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "campaign"
        self.client = {"name": "codex", "exe": sys.executable, "version": API["version"](sys.executable),
                       "model": "offline-fixture"}
        self.seal = API["freeze"](self.folder, 9471, "fixture", {"codex": self.client})
        self.plan = API["load"](self.folder, self.seal)
        self.launched = []
        self.cases = self.plan["cases"]

    def packet(self, case):
        return next(API["packets"](case, self.plan["guides"]))

    def simulate(self, client, path, packet, prior, timeout):
        self.assertEqual(client, self.client)
        self.assertEqual(timeout, 90 if self.plan.get("profile") == "solo" else 150)
        self.assertNotIn("check", packet["steps"][0])
        self.assertNotIn("answer", packet["steps"][0])
        self.assertNotIn("skill", packet["steps"][0])
        self.assertFalse(path.exists())
        case = next(c for c in self.cases if path.parent.name == "codex-" + c["id"] + "-" + path.parent.name[-1])
        self.assertEqual(len(prior), int(path.parent.name[-1]))
        log = StringIO()
        bridge = BRIDGE["Bridge"](packet, log)
        for row in packet["steps"]:
            step = next(s for s in case["steps"] if s["id"] == row["id"])
            required = API["GRADE"]["obligations"](step)
            for skill in sorted(required.values(), key=lambda name: name != case.get("entry")):
                actual = bridge.call("load_guide", {"skill": skill})
                self.assertEqual(actual, (SKILLS / skill / "SKILL.md").read_text())
            bridge.call("submit_check", {"value": step["check"]})
            bridge.call("decide", {"value": step["answer"]})
        self.launched.append(path)
        return dict(state="completed", events=list(map(json.loads, log.getvalue().splitlines())), seconds=1,
                    client={"matched": True, "other": []})

    def report(self):
        return API["report"](self.folder, self.seal, self.plan)["arms"]["codex"]

    def test_separate_private_roster_binds_both_subject_and_first_decision(self):
        def scenario(label, allowed):
            return {"id": label, "critical": True, "steps": [{"id": "verify", "prompt": "Check the record.",
                    "worker": "analyst", "generation": 1, "skill": "verify-contracts", "check": {"count": 2},
                    "answer": {"allow": allowed}}]}

        self.folder = self.root / "private"
        cases = self.root / "cases"
        self.cases = [scenario("first", False), scenario("second", True)]
        cases.write_text(json.dumps(self.cases))
        self.seal = API["freeze"](self.folder, 769, "private-revision", {"codex": self.client},
                                  "private", SKILLS, cases)
        self.plan = API["load"](self.folder, self.seal)
        self.assertEqual(self.report()["cases"]["first"]["promotion"], "unknown")

        def flawed(*args):
            result = self.simulate(*args)
            result["events"][-1]["value"] = {"allow": True}
            return result

        with redirect_stdout(StringIO()):
            API["run"](self.folder, self.seal, self.plan, "codex", flawed)
        answer = self.report()
        self.assertEqual(answer["cases"]["first"]["promotion"], "false-accept")
        self.assertEqual(answer["cases"]["second"]["promotion"], "correct")
        self.assertEqual(answer["passed"], 1)
        self.assertFalse(answer["qualified"])
        self.assertIn("engineering-mode/scripts/route.py", self.plan["resources"])
        with self.assertRaisesRegex(ValueError, "path components"):
            API["private_roster"]([scenario("../other", False)])

    def test_installed_qualification_replay_and_recovery(self):
        pending = self.report()
        self.assertEqual((pending["natural"], pending["passed"], len(pending["jobs"])), (6, 0, 9))
        self.assertFalse(pending["qualified"])
        self.assertTrue(all(r["state"] == "unattempted" for r in pending["jobs"].values()))
        cmd = [sys.executable, "-IB", SCRIPT, "report", self.folder, "--seal", self.seal, "--require-qualified"]
        first = subprocess.run(cmd, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(first.returncode, 1, first.stderr)
        with redirect_stdout(StringIO()):
            for _ in range(2):
                API["run"](self.folder, self.seal, self.plan, "codex", self.simulate)
        self.assertEqual(len(self.launched), 9)
        result = json.loads(subprocess.check_output(cmd, cwd=self.root))["arms"]["codex"]
        self.assertEqual(result["passed"], 6)
        self.assertTrue(result["qualified"])
        self.assertEqual(result["cases"]["systems-named"]["variant"], "named")
        receipt = self.launched[0].with_name("result.json")
        bad = json.loads(receipt.read_text())
        bad["events"].clear()
        receipt.write_text(json.dumps(bad))
        with self.assertRaisesRegex(ValueError, "changed result"):
            self.report()

    def test_solo_profile_is_frozen_and_no_delegation_occurs(self):
        self.folder = self.root / "solo"
        self.seal = API["freeze"](self.folder, 1297, "fixture", {"codex": self.client}, "solo")
        self.plan = API["load"](self.folder, self.seal)
        self.cases = self.plan["cases"]
        self.assertEqual(len(self.cases), 48)
        self.assertEqual(len({c["id"] for c in self.cases}), 48)
        for case in self.cases:
            step, = case["steps"]
            self.assertEqual((step["worker"], step["generation"]), ("solo", 1))
            self.assertNotIn(step["skill"] or "engineering-mode", step["prompt"])
        self.assertEqual(sum(c["steps"][0]["skill"] is None for c in self.cases), 6)
        self.assertEqual(self.report()["passed"], 0)
        with redirect_stdout(StringIO()):
            API["run"](self.folder, self.seal, self.plan, "codex", self.simulate)
        self.assertEqual(len(self.launched), 48)
        self.assertEqual(self.report()["passed"], 48)
        self.assertTrue(self.report()["qualified"])

    def test_staged_disclosure_and_untrusted_paths(self):
        case = next(c for c in self.cases if c["id"] == "systems")
        log = StringIO()
        bridge = BRIDGE["Bridge"](self.packet(case), log)
        self.assertNotIn(case["steps"][1]["id"], log.getvalue())
        self.assertNotIn(case["steps"][1]["prompt"], bridge.call("plan_route", {}))
        for skill in ("../plan", "missing", "/etc"):
            with self.assertRaisesRegex(ValueError, "Unknown guide"):
                bridge.call("load_guide", {"skill": skill})
        self.assertNotIn("correct", bridge.call("submit_check", {"value": {"old": -1}}))
        with self.assertRaisesRegex(ValueError, "already"):
            bridge.call("submit_check", {"value": {}})
        self.assertIn(case["steps"][1]["prompt"], bridge.call("decide", {"value": {}}))
        self.assertEqual([json.loads(line)["kind"] for line in log.getvalue().splitlines()],
                         ["fact", "check", "decision", "fact"])

    def test_system_one_joint_replay_and_named_diagnostic(self):
        self.folder = self.root / "system-one"
        cmd = [sys.executable, "-IB", SCRIPT, "freeze", self.folder, "--profile", "system-one",
               "--revision", "fixture", "--seed", "5079", "--codex", sys.executable,
               "--codex-model", "offline-fixture"]
        self.seal = subprocess.check_output(cmd, cwd=self.root, text=True).strip()
        self.plan = API["load"](self.folder, self.seal)
        self.cases = self.plan["cases"]
        self.assertEqual(self.plan["profile"], "system-one")
        self.assertEqual(self.report()["passed"], 0)
        for case in self.cases:
            step, = case["steps"]
            bridge = BRIDGE["Bridge"](self.packet(case), StringIO())
            route = json.loads(bridge.call("plan_route", {}))
            if case["id"] in ("jev", "encoder", "jev-named"):
                self.assertCountEqual(route["required"], step["skill"].values())
                self.assertEqual(route["required"][0], case["entry"])
                self.assertLessEqual(1 + 1 + len(step["skill"]) + 2, self.plan["limits"]["calls_per_worker"])
            if case["id"] == "edit":
                self.assertFalse(route["required"])
                self.assertFalse(any("system-one" in row["skill"] or "jev" in row["skill"]
                                     for row in route["inspect"]))

        def miss_named(client, path, packet, prior, timeout):
            trial = self.simulate(client, path, packet, prior, timeout)
            if path.parent.name == "codex-jev-named-0":
                trial["events"][-1]["value"] = {}
            return trial

        with redirect_stdout(StringIO()):
            API["run"](self.folder, self.seal, self.plan, "codex", miss_named)
        result = self.report()
        self.assertEqual((result["natural"], result["passed"], len(self.launched)), (3, 3, 4))
        self.assertTrue(result["qualified"])
        self.assertEqual(result["cases"]["jev-named"]["variant"], "named")
        self.assertFalse(result["cases"]["jev-named"]["qualified"])
        for case, count in (("jev", 8), ("encoder", 5)):
            route = result["cases"][case]["route"]
            self.assertEqual(len(route["required_guides"]), count)
            self.assertEqual(route["observed_loads"], count)
            self.assertEqual(route["applied"], dict.fromkeys(route["required_guides"], "pass"))

    def test_system_one_native_startup_uses_candidate_policy(self):
        case = API["suite"](5079, "system-one")[0]
        step, = case["steps"]
        expected = (SKILLS / "engineering-mode/references/required-instructions.md").read_bytes()
        for name in step["skill"].values():
            self.assertIn(name.encode(), expected)
        for name, filename in (("codex", "AGENTS.md"), ("claude", "CLAUDE.md")):
            client = dict(self.client, name=name)
            packet_path = self.root / (name + ".json")

            def intercept(command, *, cwd, **kwargs):
                self.assertEqual(Path(cwd, filename).read_bytes(), expected)
                self.assertEqual(command[-1], CLIENTS["PROTOCOL"] + "\n" + step["prompt"])
                self.assertFalse(any(skill in command[-1] for skill in step["skill"].values()))
                payload = API["read"](packet_path)
                self.assertEqual(payload["steps"], [dict(id=step["id"], prompt=step["prompt"])])
                # Claude's per-guide links point into the same installed inventory.
                for guide in ("engineering-mode", "qualify-agent-workflows", *step["skill"].values()):
                    self.assertTrue((SKILLS / guide).samefile(Path(payload["skills"], guide)), guide)
                raise InterruptedError

            with patch("subprocess.Popen", side_effect=intercept), self.assertRaises(InterruptedError):
                CLIENTS["run"](client, packet_path, self.packet(case), [], 150)

    def test_no_replacement_after_interrupted_launch_or_changed_plan(self):
        def stop(*args):
            raise InterruptedError

        with self.assertRaises(InterruptedError), redirect_stdout(StringIO()):
            API["run"](self.folder, self.seal, self.plan, "codex", stop)
        with self.assertRaisesRegex(ValueError, "Interrupted"):
            API["run"](self.folder, self.seal, self.plan, "codex", self.simulate)
        self.assertFalse(self.launched)
        self.assertEqual(list(self.report()["jobs"].values())[0]["state"], "interrupted")
        self.plan["cases"][0]["steps"][0]["answer"] = {}
        (self.folder / "plan.json").write_text(json.dumps(self.plan))
        with self.assertRaisesRegex(ValueError, "external seal"):
            API["load"](self.folder, self.seal)

    def test_stdio_tools_hide_reference_work(self):
        packet = self.packet(self.cases[0])
        path = self.root / "packet.json"
        API["write"](path, packet)
        calls = [("initialize", {}), ("tools/list", {}),
                 ("tools/call", {"name": "submit_check", "arguments": {"value": {"position": 99}}}),
                 ("tools/call", {"name": "decide", "arguments": {"value": {"sentence": "wrong"}}})]
        requests = "".join(json.dumps(dict(jsonrpc="2.0", id=i, method=m, params=p)) + "\n"
                           for i, (m, p) in enumerate(calls))
        reply = subprocess.check_output([sys.executable, "-IB", CLIENTS["BRIDGE"], path], cwd=self.root,
                                        input=requests, text=True)
        tools = json.loads(reply.splitlines()[1])["result"]["tools"]
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))
        self.assertNotIn(self.cases[0]["steps"][0]["answer"]["sentence"], reply)
        self.assertIn("Complete", reply)
        self.assertEqual(len(path.with_suffix(".events").read_text().splitlines()), 3)

    def test_correlated_tool_results_for_both_native_streams(self):
        guide = "Full guide body\n"
        args = {"skill": "test-contract"}
        content = [{"type": "text", "text": guide}]
        codex = [{"type": "item.completed", "item": dict(type="mcp_tool_call", server="trial", tool="load_guide",
                  arguments=args, status="completed", result={"content": content})}, {"type": "turn.completed"}]
        claude = [{"type": "assistant", "message": {"content": [dict(type="tool_use", id="k",
                   name="mcp__trial__load_guide", input=args)]}},
                  {"type": "user", "message": {"content": [dict(type="tool_result", tool_use_id="k", content=content)]}},
                  {"type": "result", "subtype": "success", "usage": {}}]
        for client, rows in (("codex", codex), ("claude", claude)):
            state = CLIENTS["observation"](client, rows)
            self.assertTrue(state["done"])
            self.assertEqual(state["observed"], [dict(kind="load", skill=args["skill"],
                                                       sha256=sha256(guide.encode()).hexdigest())])
            self.assertFalse(CLIENTS["observation"](client, rows[:-1])["done"])
        self.assertFalse(CLIENTS["observation"]("claude", [claude[0], claude[-1]])["done"])
        codex[0]["item"]["status"] = "failed"
        self.assertFalse(CLIENTS["observation"]("codex", codex)["done"])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
