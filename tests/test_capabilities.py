"""Prove structural coverage on the candidate and exercise the protected migration in both directions."""

import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/engineering-mode/scripts"
TRANSITION = run_path(str(SCRIPTS / "successor.py"))
C = TRANSITION["CAPS"]
D = C["CONTRACTS"]
INDEX_PATH = C["INDEX"]
T = TRANSITION["TICKET"]


def replace(files, name, edit):
    value = json.loads(files[name])
    edit(value)
    if name == C["FORMAL"]["TARGETS"]:
        # Keep the mutant within the reader's budget so the semantic check runs.
        return {**files, name: json.dumps(value, sort_keys=True, separators=(",", ":")).encode()}
    return {**files, name: C["encode"](value)}


class CapabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = C["checkout"](ROOT)
        for area in (".nyestack", ".github"):
            for path in (ROOT / area).rglob("*"):
                if path.is_file():
                    cls.inputs[path.relative_to(ROOT).as_posix()] = path.read_bytes()

    def test_idempotent_generation_and_resumption_after_partial_write(self):
        original = self.inputs
        fresh = C["generate"](original)
        self.assertEqual({p: original[p] for p in fresh}, fresh)
        interrupted = {**original, C["CASES"]: b"unfinished"}
        with self.assertRaisesRegex(ValueError, "generated view"):
            C["reconcile"](interrupted)
        self.assertEqual(C["generate"](interrupted), fresh)
        with self.assertRaisesRegex(ValueError, "Reserve.lean"):
            C["reconcile"]({**original, "skills/verify-contracts/references/lean/Reserve.lean": b"changed"})
        cases = json.loads(fresh[C["CASES"]])["cases"]
        data = json.loads(fresh[INDEX_PATH])
        self.assertEqual(cases.keys(), data["skills"].keys())
        self.assertTrue(all(case["accept"] != case["reject"] for case in cases.values()))
        self.assertEqual(data["skills"]["comment-code"]["consumes"], ["enforce-lint-rules"])
        self.assertEqual(data["skills"]["verify-contracts"]["formal"],
                         ["skills/verify-contracts/references/lean/Reserve.lean"])
        self.assertEqual(data["skills"]["solve-constraints"]["examples"]["solve-constraints/scripts/check.py"],
                         ["python3", "-IB", "engineering-mode/scripts/science.py", "solve-constraints",
                          "solve-constraints/examples/problem.json", "solve-constraints/examples/evidence.json"])

    def test_reader_rejects_duplicate_ownerless_and_unknown_versions(self):
        for edit in (lambda d: d.update(version=2), lambda d: d.update(version=True),
                     lambda d: d["skills"]["allocate-work"].update(owner=""),
                     lambda d: d["skills"]["allocate-work"].update(profile="execute-anything"),
                     lambda d: d["skills"]["allocate-work"].update(command="untrusted"),
                     lambda d: d["skills"]["allocate-work"].update(consumes=["unknown-provider"]),
                     lambda d: d["legacy"].append("future-guide")):
            with self.assertRaises(ValueError):
                C["generate"](replace(self.inputs, D, edit))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            C["generate"]({**self.inputs, D: b'{"version":1,"version":1}'})

    def test_new_skill_moved_exception_unclaimed_resource_and_orphan_helper(self):
        for name in ("skills/new-skill/SKILL.md", "skills/allocate-work/notes.md",
                     "skills/verify-contracts/references/lean/Neighbor.lean", "examples/new.anything"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name.split("/")[1]):
                C["generate"]({**self.inputs, name: b"x"})
        roles = {"skills/a/scripts/root.py": "tool", "skills/a/scripts/helper.py": "helper"}
        with self.assertRaisesRegex(ValueError, "orphan helpers"):
            C["import_graph"]({p: b"# helper.py is not imported" for p in roles}, roles)
        graph = C["import_graph"](dict(zip(roles, (b"import helper", b"pass"))), roles)
        self.assertEqual(graph["skills/a/scripts/root.py"], ["skills/a/scripts/helper.py"])
        draft = C["draft"]("compare-sets", "Set theory reviewers", "review")
        self.assertEqual(draft["contract"]["output"], "compare-sets.v1")
        self.assertEqual(len(draft["cases"]), 5)
        self.assertIsNone(draft["controls"]["reject"])
        with self.assertRaises(ValueError):
            C["draft"]("../entry", "x", "review")

    def test_installed_public_planner_binds_shared_imports_and_reports_missing_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            for name in ("engineering-mode", "solve-constraints", "compose-guarantees"):
                shutil.copytree(ROOT / "skills" / name, root / name)
            action = [sys.executable, "-IB", root / "engineering-mode/scripts/route.py", "show", "solve-constraints"]
            def observe():
                return json.loads(subprocess.check_output(action, cwd=tmp, timeout=20))
            first = observe()
            self.assertFalse(first["capability"]["changed"])
            self.assertIn("compose-guarantees/scripts/attest.py", first["capability"]["files"])
            problem = root / "solve-constraints/examples/problem.json"
            problem.write_bytes(b"{}")
            changed = observe()
            self.assertNotEqual(changed["capability"]["actual_sha256"], first["capability"]["actual_sha256"])
            self.assertIn("solve-constraints/examples/problem.json", changed["capability"]["changed"])
            self.assertNotIn("example", changed["tool_notes"][0])
            problem.unlink()
            last = observe()
            self.assertIn("solve-constraints/examples/problem.json", last["capability"]["missing"])
            self.assertFalse(last["capability"]["ready_for_review"])

    def test_separate_preapproval_cannot_authorize_another_tree_or_weaken_the_old_gate(self):
        base = self.inputs
        name = ".nyestack/contracts.json"
        def change(d):
            d["contracts"]["source-coverage"]["promise"] += " Updated."
        next_policy = replace(base, name, change)
        approval = TRANSITION["proposal"](base, next_policy, "Exact successor fixture")
        approved = {**base, T: C["encode"](approval)}
        with self.assertRaisesRegex(ValueError, "unapproved changes"):
            TRANSITION["authorize"](base, next_policy)
        with self.assertRaisesRegex(ValueError, "alone"):
            TRANSITION["authorize"](base, {**next_policy, T: approved[T]})
        self.assertEqual(TRANSITION["authorize"](base, approved), {})
        permitted = {**next_policy, T: approved[T]}
        context = TRANSITION["authorize"](approved, permitted)
        self.assertEqual(context, {"successor_sha256": approval["successor_sha256"]})
        with self.assertRaisesRegex(ValueError, "unapproved changes"):
            TRANSITION["authorize"](approved, replace(permitted, name, change))
        broken = replace(permitted, name, lambda obj:
                         obj["contracts"]["source-coverage"]["stages"]["merge"]["checks"]["lint-bytes"]
                         ["rule"].update(limit=999999999))
        with self.assertRaisesRegex(ValueError, "preserve original"):
            TRANSITION["obligations"](base, broken)
        modified = replace(base, C["FORMAL"]["TARGETS"], lambda t:
                           t["modules"].pop(next(iter(t["modules"]))))
        self.assertLessEqual(len(modified[C["FORMAL"]["TARGETS"]]), TRANSITION["GATE"]["LIMIT"])
        with self.assertRaisesRegex(ValueError, "existing target"):
            TRANSITION["obligations"](base, modified)

    def test_an_approval_can_never_expand_legacy_status(self):
        prior = replace(self.inputs, D, lambda d: d.update(legacy=[]))
        after = replace(prior, D, lambda d: d.update(legacy=["verify-contracts"]))
        with self.assertRaisesRegex(ValueError, "legacy list"):
            TRANSITION["obligations"](prior, after)


if __name__ == "__main__":
    unittest.main()
