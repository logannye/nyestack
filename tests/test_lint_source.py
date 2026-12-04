"""Exercise the fast public CLI from a consumer checkout without installing or importing candidate code."""
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts/lint_source.py"


class LintSourceTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.name = "src/helper with space.py"
        self.path = self.root / self.name
        self.path.parent.mkdir()

    def run_cli(self, *paths):
        return subprocess.run([sys.executable, "-B", str(TOOL), "--", *paths], cwd=self.root,
                              text=True, capture_output=True, timeout=10)

    def test_reports_all_findings_and_rerun_command_replays_the_unstaged_file(self):
        self.path.write_text("def f(*, rows={}):\n    try:\n        return rows\n    except:\n        return None\n")
        untrusted = self.root / "skills/engineering-mode/scripts/lint_source.py"
        untrusted.parent.mkdir(parents=True)
        untrusted.write_text("raise AssertionError('never suggest running a separate untrusted helper')")
        out = self.run_cli(self.name)
        self.assertEqual(out.returncode, 1)
        self.assertIn(f"{self.name}:1:15: NYE002 Mutable literal default is shared", out.stderr)
        self.assertIn(f"{self.name}:4:5: NYE001 Bare except catches cancellation", out.stderr)
        self.assertIn("Fix: Catch the specific recoverable exception.", out.stderr)
        command = next(line.split("Recheck: ", 1)[1] for line in out.stderr.splitlines() if "Recheck: " in line)
        self.assertEqual(shlex.split(command)[-1], self.name)
        again = subprocess.run(shlex.split(command), cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual((again.returncode, again.stderr), (1, out.stderr))
        self.path.write_text("def f(rows=None):\n    try:\n        return list(rows or ())\n    except TypeError:\n        return []\n")
        self.assertEqual(self.run_cli(self.name).returncode, 0)

    def test_rules_distinguish_consequential_code_from_comment_text_and_valid_alternatives(self):
        cases = [
            ("def f(a=[], /): pass", "NYE002"),
            ("async def f(*, a={1}): pass", "NYE002"),
            ("f = lambda x={}: x", "NYE002"),
            ("f = lambda é, x={}: x", "1:17: NYE002"),
            ("def f():\r    try: pass\r    except: pass\r", "3:5: NYE001"),
            ("# except:\ndef f(x=()): return 'rows=[]'", None),
            ("try: pass\nexcept (KeyError, ValueError): pass", None),
            ("def f(x=None): return [] if x is None else x", None),
            ("def broken(:", "NYE000"),
        ]
        for contents, expected in cases:
            with self.subTest(contents=contents):
                self.path.write_bytes(contents.encode("utf-8"))
                out = self.run_cli(self.name)
                self.assertEqual(out.returncode, 0 if expected is None else 1, out.stderr)
                if expected:
                    self.assertIn(expected, out.stderr)
                    self.assertIn("Recheck: ", out.stderr)

    def test_unsupported_inputs_fail_without_claiming_a_pass(self):
        self.path.write_bytes(b"\xff")
        out = self.run_cli(self.name)
        self.assertEqual(out.returncode, 1)
        self.assertIn("NYE000", out.stderr)
        link = self.root / "link.py"
        link.symlink_to(self.path)
        for name in ("link.py", "../elsewhere.py", str(self.path), "missing.py"):
            with self.subTest(name=name):
                out = self.run_cli(name)
                self.assertNotEqual(out.returncode, 0)
                self.assertNotIn("passed", out.stdout)
