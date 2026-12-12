"""Drive the installed import collector against inert two-parent Git histories."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "skills/assess-impact/scripts/collect_imports.py"


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.env = {"PATH": os.environ["PATH"], "HOME": tmp.name, "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_NOSYSTEM": "1", "LC_ALL": "C"}
        self.git("init", "-q")
        self.put("api.py", "import rank as r, scores\nraise RuntimeError('must never run')\n")
        self.put("rank.py", "from previous import value\n")
        self.put("previous.py", "value = 1\n")
        self.put("scores.py", "import rank\n")
        self.put("fallback.py", "return_value = 11\n")
        self.put("unrelated.py", "import foreign\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "published baseline")
        self.base = self.git("rev-parse", "HEAD")
        self.put("label", "branch work")
        self.git("add", "label")
        self.git("commit", "-qm", "branch")
        self.head = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.email=tests@example.invalid", "-c",
                                        "user.name=Test", *args], cwd=self.repo, env=self.env, text=True).strip()

    def put(self, name, data):
        (self.repo / name).write_text(data, encoding="utf-8")

    def combine(self):
        self.git("add", "-A")
        return self.git("commit-tree", self.git("write-tree"), "-p", self.base, "-p", self.head, "-m", "combined")

    def collect(self, candidate, *entries, failure=None):
        sub = self.repo / "inner"
        sub.mkdir(exist_ok=True)
        options = [v for e in entries for v in ("--entry", e)]
        proc = subprocess.run([sys.executable, "-IB", TOOL, "--repo", ".", "--base", self.base,
                               "--head", self.head, "--candidate", candidate, *options],
                              cwd=sub, env=self.env, text=True, capture_output=True, timeout=15)
        if failure is not None:
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertIn("NYE-IMPORT-001", proc.stderr)
            self.assertIn(failure, proc.stderr)
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_union_includes_old_and_new_transitive_imports_and_cycles(self):
        (self.repo / "previous.py").unlink()
        self.put("rank.py", "def score():\n    import revised\n")
        self.put("revised.py", "from rank import score\n")
        merged = self.combine()
        self.put("api.py", "not valid Python")
        self.assertEqual(self.collect(merged, "pricing=api.py", "other=rank.py", "pricing=fallback.py"),
                         {"base": self.base, "candidate": merged,
                          "inputs": {"pricing": ["api.py", "fallback.py", "previous.py", "rank.py", "revised.py", "scores.py"],
                                     "other": ["previous.py", "rank.py", "revised.py"]}})

    def test_unsupported_imports_block_without_partial_inventory(self):
        for source, expected in (("from . import rank", "absolute"), ("import absent", "absent.py"),
                                 ("import rank.extra", "rank.extra"), ("import sys", "sys"),
                                 ("load = __import__", "dynamic"), ("import ??", "api.py"),
                                 ("# coding: latin-1", "encoding"), ("x" * 131073, "131072")):
            with self.subTest(expected=expected):
                self.put("api.py", source)
                self.collect(self.combine(), "good=scores.py", "bad=api.py", failure=expected)

    def test_invalid_entry_symlink_and_wrong_parents_hold(self):
        self.collect(self.combine(), "pricing=../api.py", failure="flat local module")
        symlink = self.repo / "api.py"
        symlink.unlink()
        symlink.symlink_to("scores.py")
        self.collect(self.combine(), "pricing=api.py", failure="regular root")
        self.collect(self.base, "pricing=api.py", failure="candidate.parents")
