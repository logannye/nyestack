"""Keep the original denominators and legitimate narrower claims executable after migration."""

import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
SKILLS = ROOT / "skills"
ROUTER = SKILLS / "engineering-mode"
INVENTORY = run_path(str(ROUTER / "scripts/inventory.py"))


class BaselineTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)

    def execute(self, program, *args, expected=0):
        result = subprocess.run([sys.executable, "-IB", program, *args], cwd=self.tmp,
                                text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, expected, result.stderr)
        return result.stderr if expected == 2 else json.loads(result.stdout)

    def edit(self, path, edit):
        obj = json.loads(path.read_bytes())
        edit(obj)
        out = self.tmp / path.name
        out.write_text(json.dumps(obj))
        return out

    def test_snapshot_includes_controls_and_all_named_harnesses(self):
        raw = (TESTS / "baselines/948c475.json").read_bytes()
        self.assertEqual(INVENTORY["digest"](raw), "ded19086886dfe9688de12758bfcedcf2be1664a42581a17b3a044a86e1fd605")
        records = json.loads(raw)
        self.assertEqual(len(records), 842)
        self.assertEqual(sum(k.endswith("/SKILL.md") for k in records), 212)
        self.assertEqual([k for k in records if INVENTORY["classify"](k)[1] == "unclassified"], [])
        targets = json.loads((TESTS / "baselines/948c475-formal.json").read_bytes())
        self.assertEqual(len(targets), 30)
        self.assertEqual({t["path"]: t["sha256"] for t in targets},
                         {k: v for k, v in records.items() if k.endswith(INVENTORY["FORMAL"])})
        for target in targets:
            self.assertTrue(target["harnesses"])
            self.assertLessEqual(set(target["harnesses"]), records.keys())
        # A scheduled workflow alone could not demonstrate which declarations it replayed.
        added = "skills/verify-contracts/references/lean/Neighbor.lean"
        for prop in ("False", "True"):
            changed = {**records, added: INVENTORY["digest"](f"theorem witness : {prop} := by decide\n".encode())}
            self.assertEqual(INVENTORY["differences"](records, changed), {added: "added"})

    def test_installed_drift_and_missing_tool_are_independent(self):
        root = "skills/summit-training-data-test-questions/"
        rows = {root + path: INVENTORY["digest"](b"released") for path in ("SKILL.md", "references/author-workbench.md")}
        for name in rows:
            path = self.tmp / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"local")
        self.assertEqual(INVENTORY["installed"](rows, self.tmp / "skills"), {k: "modified" for k in rows})
        result = self.execute(ROUTER / "scripts/inventory.py", "--repo", ROOT, "--project", self.tmp,
                              "--tool", "missing-example-checker-v1000", expected=1)
        self.assertEqual(result["missing_tools"], ["missing-example-checker-v1000"])
        self.assertEqual({Path(p).name for p in result["instruction_delta"]}, {"CLAUDE.md", "AGENTS.md"})
        self.assertFalse((self.tmp / "AGENTS.md").exists())

    def test_ordering_alone_has_no_shared_observation_semantics(self):
        # Isolate module globals. Both original observations are genuine, independent facts.
        sample = run_path(str(TESTS / "test_composition.py"))
        case = sample["CompositionTests"]()
        case.setUp()
        self.addCleanup(case.doCleanups)
        for name, limit in (("cache", 40), ("worker", 20)):
            rule = {"kind": "interval", "unit": "ms", "min": 0, "max": limit}
            sample["RULES"][name] = rule
            case.data["contracts"][name]["stages"]["merge"]["checks"]["joint"]["rule"] = rule
            sample["FACTS"][name] = {"unit": "ms", "min": 0, "max": limit}
        case.prepare()
        for upper, copy, code in ((20, 20, 0), (40, 20, 0), (40, 40, 1)):
            for name, value in (("cache", upper), ("worker", copy)):
                case.issue(name, facts={"unit": "ms", "min": 0, "max": value})
            case.verify(code=code)

    def test_conjunction_and_transfer_are_separate_claims(self):
        tool = ROUTER / "scripts/science.py"
        ex = ROUTER / "examples"
        triangle = ex / "triangle.json"
        witnesses = ex / "witnesses.json"
        original = self.execute(tool, "bundle", triangle, witnesses)
        other = self.edit(triangle, lambda x: x["checks"][2].update(
            problem={"variables": 3, "clauses": [[1], [-1]], "claim": "unsat"}))
        local = self.execute(tool, "bundle", other, witnesses)
        self.assertEqual((local["scope"], local["status"], len(local["checks"])), ("conjunction", "verified", 4))
        error = self.execute(tool, "bundle", other, witnesses, "--expect", original["problem_sha256"], expected=2)
        self.assertIn("problem digest changed", error)
        net, obs = ex / "network.json", ex / "observations.json"
        self.assertEqual([t["status"] for t in self.execute(tool, "network", net, obs)["transfers"]], ["verified"] * 2)
        bad = self.edit(net, lambda x: x["checks"][3]["claim"].update(partition=[0] * 16))
        result = self.execute(tool, "network", bad, obs, expected=1)
        self.assertEqual([t["status"] for t in result["transfers"]], ["refuted"] * 2)
        local = self.execute(tool, "network", self.edit(bad, lambda x: x.pop("transfers")), obs)
        self.assertEqual((local["status"], len(local["checks"]), local.get("transfers", [])), ("verified", 6, []))

    def test_scheduling_is_provisional_and_successful_diagnostic_can_be_negative(self):
        plan = SKILLS / "plan-proof-reductions"
        args = [plan / "scripts/plan.py", plan / "examples/ramsey.json", "--records"]
        records = plan / "examples/reviewed.json"
        before = self.execute(*args, records)
        after = self.execute(*args, self.edit(records, lambda rows: rows[0].update(evidence="0" * 64)))
        self.assertEqual(after["state"], "work")
        self.assertNotEqual(before["jobs"][0]["ticket"], after["jobs"][0]["ticket"])
        study = SKILLS / "audit-paper-claims"
        result = self.execute(study / "scripts/check_research.py", "inspect", study / "examples/transfer.json")
        self.assertEqual(result["status"], "unreviewed")
        loss = result["comparisons"]["loss"]
        self.assertEqual((loss["criterion"], loss["coverage"], loss["candidate"], loss["by_group"]["B"]),
                         ("missed", "incomplete", "19/20", "1/10"))


if __name__ == "__main__":
    unittest.main()
