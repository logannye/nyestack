"""Qualify the protected repository adapter against independent Git fixtures using the public command."""

import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/engineering-mode/scripts/verify_repository_lint.py"


class RepositoryGuaranteeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q")
        self.put(".nyestack/guarantees.json", json.dumps({
            "version": 1,
            "guarantees": [json.loads((ROOT / ".nyestack/guarantees.json").read_text())["guarantees"][0]],
        }))
        self.put("examples/a/test.py", "answer = 42\n")
        self.base = self.commit("base")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                        *args], cwd=self.root, env=self.env, text=True).strip()

    def put(self, path, data):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(data)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def verify(self):
        head = self.commit("candidate")
        args = [sys.executable, "-I", "-B", str(SCRIPT), "--repo", str(self.root),
                "--base", self.base, "--head", head, "--candidate", head, "--target", "example:main"]
        return subprocess.run(args, text=True, capture_output=True, env=self.env, timeout=30)

    def enroll(self):
        # Preserve the deployed two-guarantee reader as a compatibility fixture.
        for name in ("contracts.json", "guarantees.json"):
            self.put(".nyestack/" + name, (ROOT / "tests/baselines" / ("948c475-" + name)).read_text())
        self.put(".nyestack/skill-policy.json", (ROOT / ".nyestack/skill-policy.json").read_text())
        rules = json.loads((ROOT / ".nyestack/skill-policy.json").read_text())["rules"]
        for skill in {r["skill"] for r in rules} | {"gate-integration"}:
            self.put(f"skills/{skill}/SKILL.md", skill)
        self.base = self.commit("trusted composition rules")

    def test_classified_source_is_observed_and_charged_once_per_path(self):
        self.enroll()
        source = "raise SystemExit(99)\n"
        self.put("skills/test/a.py", source)
        self.put("skills/test/b.py", source)
        verified = self.verify()
        self.assertEqual(verified.returncode, 0, verified.stderr)
        result = json.loads(verified.stdout)
        self.assertEqual(result["files_checked"], 3)
        self.assertEqual(set(result["observations"]), {
            "shipped-python-lint/all-shipped-python",
            "source-coverage/classified-paths",
            "source-coverage/lint-bytes",
        })
        totals = result["observations"]["source-coverage/lint-bytes"]["totals"]
        self.assertEqual(totals, {"merge": len("answer = 42\n") + 2 * len(source)})

    def test_successor_policy_must_remain_usable_by_the_controller(self):
        self.enroll()
        name = ".nyestack/skill-policy.json"
        rules = json.loads((self.root / name).read_text())
        for change in ({"version": 2}, {"require_delivery": "no"}, {"require_delivery": True},
                       {"require_delivery": False}):
            with self.subTest(change=change):
                self.git("checkout", "-q", "--detach", self.base)
                self.put(name, json.dumps({**rules, **change}))
                result = self.verify()
                if change.get("require_delivery") is False:
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(name, result.stderr)

    def test_dangling_skill_cannot_enter_successor_policy(self):
        self.enroll()
        name = ".nyestack/skill-policy.json"
        policy = json.loads((self.root / name).read_text())
        rule = next(r for r in policy["rules"] if r["skill"] == "qualify-release")
        rule["skill"] = "qualify-releas"
        self.put(name, json.dumps(policy))
        held = self.verify()
        self.assertNotEqual(held.returncode, 0)
        self.assertIn("NYE-COVERAGE-003", held.stderr)
        self.assertIn("qualify-releas", held.stderr)

    def test_policy_cannot_abandon_an_unchanged_writer(self):
        self.enroll()
        name = ".nyestack/skill-policy.json"
        rules = json.loads((self.root / name).read_text())
        rule = next(r for r in rules["rules"] if r["check"] == "python-lint")
        rule["paths"].remove("examples/*.py")
        self.put(name, json.dumps(rules))
        held = self.verify()
        self.assertNotEqual(held.returncode, 0)
        self.assertIn("NYE-COVERAGE-001", held.stderr)
        self.assertIn("examples/a/test.py", held.stderr)
        self.assertIn("python-lint", held.stderr)

    def test_new_format_holds_but_the_adjacent_data_file_is_allowed(self):
        self.enroll()
        self.put("skills/new/component.other", "inert fixture")
        held = self.verify()
        self.assertNotEqual(held.returncode, 0)
        self.assertIn("NYE-COVERAGE-001", held.stderr)
        self.git("checkout", "-q", "--detach", self.base)
        self.put("skills/new/component.txt", "inert fixture")
        accepted = self.verify()
        self.assertEqual(accepted.returncode, 0, accepted.stderr)

    def test_typed_handler_and_inert_candidate(self):
        self.put("skills/test/scripts/app.py", "raise SystemExit(77)\ntry: pass\nexcept ValueError: pass\n")
        proc = self.verify()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        observed = json.loads(proc.stdout)
        self.assertEqual((observed["verdict"], observed["files_checked"], observed["candidate"]),
                         ("pass", 2, self.git("rev-parse", "HEAD")))
        self.assertEqual(len(observed["evidence_sha256"]), 64)

    def test_unchanged_file_in_the_candidate_must_also_pass(self):
        self.put("examples/a/test.py", "try: pass\nexcept: pass\n")
        self.base = self.commit("legacy defect")
        self.put("skills/test/scripts/app.py", "answer = 42\n")
        proc = self.verify()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("examples/a/test.py:2:1: NYE001", proc.stderr)
        self.assertIn("Recheck:", proc.stderr)

    def test_narrowed_policy_holds_and_additive_selector_passes(self):
        name = ".nyestack/guarantees.json"
        policy = json.loads((self.root / name).read_text())
        selectors = policy["guarantees"][0]["paths"]
        selectors.remove("skills/*.py")
        self.put(name, json.dumps(policy))
        held = self.verify()
        self.assertNotEqual(held.returncode, 0)
        self.assertIn("restore the enrolled Python selectors", held.stderr)
        self.git("checkout", "-q", "--detach", self.base)
        selectors.extend(["skills/*.py", "docs/example.md"])
        self.put(name, json.dumps(policy))
        allowed = self.verify()
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertEqual(json.loads(allowed.stdout)["verdict"], "pass")

    def test_documentation_change_reports_scope(self):
        self.put("docs/example.md", "A guide.\n")
        proc = self.verify()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Not applicable", proc.stdout)

    def test_empty_inventory_holds_and_missing_policy_holds(self):
        (self.root / "examples/a/test.py").unlink()
        proc = self.verify()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("empty scan", proc.stderr)
        self.git("checkout", "-q", "--detach", self.base)
        (self.root / ".nyestack/guarantees.json").unlink()
        proc = self.verify()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("restore the regular policy file", proc.stderr)


if __name__ == "__main__":
    unittest.main()
