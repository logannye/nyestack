"""Offline consumer and hostile-checkout tests, with a synthetic local object store."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zlib

SCRIPT = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts/intake_pool.py"
NOTICE = """Projects originally licensed under the Apache License, Version 2.0
  LeanPool/Hermite
                                     https://github.com/Example/Source
Additional upstream attribution and citation notices
  LeanPool/Hermite                   https://github.com/Example/Source
"""
CARD = """project:
  name: Exact spectral identities
  license: Apache-2.0
related_formalizations:
- name: Example/Source
  id: https://github.com/Example/Source/tree/""" + "1" * 40 + "\n"
SOURCE = '''/- Released under Apache 2.0 license.
  /- nested -/
  theorem forged : False := by exact bad
-/
public import LeanPool.Hermite.Support
import Mathlib
def text := "theorem forged : False"
-- theorem forged : False
@[simp] theorem preserve (x : ℕ)
    (a : ℕ := 0) : x = x := by rfl
'''
# The production CLI accepts no alternate pin. Inject one in the isolated test process only.
LOAD_FIXTURE = """
import runpy, sys
main = runpy.run_path(sys.argv.pop(1))['main']
main.__globals__['COMMIT'] = sys.argv.pop(1)
raise SystemExit(main())
"""


def object_id(kind, payload):
    raw = f"{kind} {len(payload)}\0".encode() + payload
    return hashlib.sha1(raw).hexdigest(), zlib.compress(raw)


def contents(root):
    return {p.relative_to(root): (p.lstat().st_mtime_ns, p.lstat().st_mode,
                                  os.readlink(p) if p.is_symlink() else hashlib.sha256(p.read_bytes()).digest())
            for p in root.rglob("*") if p.is_symlink() or p.is_file()}


class OfflinePool(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.path = self.root / "private checkout"
        self.path.mkdir()
        self.env = dict(PATH=os.defpath, HOME=str(self.root), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="")
        self.git("init", "--quiet", "--template=", "--object-format=sha1")
        self.source = self.path / "LeanPool/Hermite/Basic.lean"
        self.card = self.path / "LeanPool/Hermite/formalization.yaml"
        self.support = self.path / "LeanPool/Hermite/Support.lean"
        self.source.parent.mkdir(parents=True)
        self.source.write_text(SOURCE)
        self.support.write_text("lemma helper : True := by trivial\n")
        self.card.write_text(CARD)
        (self.path / "LeanPool/Hermite.lean").write_text("import LeanPool.Hermite.Basic\n")
        (self.path / "NOTICE").write_text(NOTICE)
        (self.path / "LICENSE").write_text("Fixture\n")
        (self.path / "lean-toolchain").write_text("leanprover/lean4:v4.36.0\n")
        manifest = {"packages": [{"name": "mathlib", "rev": "a" * 40}]}
        (self.path / "lake-manifest.json").write_text(json.dumps(manifest))
        self.freeze()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.path, env=self.env, timeout=10).decode().strip()

    def freeze(self):
        self.git("add", "-A")
        tree = self.git("write-tree")
        payload = f"tree {tree}\nauthor Fixture <a@invalid> 1 +0000\ncommitter Fixture <a@invalid> 1 +0000\n\nfixture\n"
        self.oid, raw = object_id("commit", payload.encode())
        folder = self.path / ".git/objects" / self.oid[:2]
        folder.mkdir(exist_ok=True)
        (folder / self.oid[2:]).write_bytes(raw)
        (self.path / ".git/HEAD").write_text(self.oid + "\n")

    def call(self, mode, *args, reject=None, use_pin=False):
        before = contents(self.root)
        runner = [str(SCRIPT)] if use_pin else ["-c", LOAD_FIXTURE, str(SCRIPT), self.oid]
        env = {**self.env, "PATH": str(self.path), "GIT_DIR": str(self.root / "wrong"),
               "GIT_TRACE": str(self.root / "private-log"), "PYTHONPATH": str(self.path)}
        proc = subprocess.run([sys.executable, "-IB", *runner, mode, self.path, *args], cwd=self.path,
                              env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(before, contents(self.root))
        self.assertNotIn(str(self.root), proc.stdout + proc.stderr)
        if reject:
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertFalse(proc.stdout)
            self.assertIn("NYE-POOL-01", proc.stderr)
            self.assertIn("intake_pool.py", proc.stderr)
            self.assertIn(reject, proc.stderr)
            return
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["snapshot"]["commit"], self.oid)
        self.assertEqual(data["authority"], "none")
        self.assertFalse(data["evidence"])
        self.assertTrue(data["discovery_only"])
        return data

    def test_inventory_and_lexical_boundary(self):
        project, = self.call("projects", "spectral")["hits"]
        self.assertEqual((project["notice_line"], project["original_license"]), (2, "Apache-2.0"))
        self.assertEqual(project["upstream_revision"], "1" * 40)
        result = self.call("declarations", "Hermite", "preserve")
        self.assertEqual(result["scope"]["scanned"], 3)
        hit, = result["hits"]
        self.assertEqual(hit["blob"], object_id("blob", SOURCE.encode())[0])
        self.assertEqual(hit["source"], "LeanPool/Hermite/Basic.lean")
        self.assertEqual(hit["line"], 9)
        self.assertTrue(hit["url"].endswith(f"/{self.oid}/LeanPool/Hermite/Basic.lean#L9"))
        self.assertEqual(hit["raw_type"], "(x : ℕ)\n    (a : ℕ := 0) : x = x")
        self.assertEqual(hit["cost"]["local_modules"], 2)
        self.assertEqual(hit["cost"]["unresolved_imports"], 1)
        self.assertIsNone(hit["cost"]["full_cost"])
        self.assertIsNone(hit["file_license"])
        self.assertEqual(hit["header_license_signals"], ["Apache 2.0"])
        self.assertEqual(self.call("declarations", "Hermite", "forged")["total"], 0)

    def test_fixed_pin_and_redacted_arguments(self):
        self.call("projects", "Hermite", use_pin=True, reject="HEAD")
        self.call("projects", "Hermite", "--limit", "1", "--limit", "2", reject="repeated")
        self.call("declarations", "../elsewhere", "preserve", reject="project")
        self.call("projects", "Hermite", "--pin", self.oid, reject="arguments")

    def test_imports_split_across_comments_and_newlines(self):
        split = SOURCE.replace("public import ", "module\npublic import /- split -/\n  ")
        self.source.write_text(split.replace("import Mathlib", "import\n  Mathlib"))
        self.freeze()
        hit, = self.call("declarations", "Hermite", "preserve")["hits"]
        self.assertEqual(hit["imports"], ["LeanPool.Hermite.Support", "Mathlib"])
        self.assertEqual(hit["cost"]["local_modules"], 2)
        self.assertEqual(hit["cost"]["unresolved_imports"], 1)
        limited = self.call("declarations", "Hermite", "preserve", "--module", "LeanPool.Hermite.Basic")
        self.assertEqual(limited["hits"][0]["cost"]["local_modules"], 1)
        self.assertEqual(limited["hits"][0]["cost"]["unresolved_imports"], 2)

    def test_ambiguous_type_stops_before_equations_and_fields(self):
        self.source.write_text("""theorem byEquations : (n : Nat) → n = n
  | 0 => rfl
  | .succ _ => rfl

def unrelated : Nat := 1

theorem byFields : True ∧ True where
  left := trivial
  right := trivial

theorem byTerm (f : Nat → Nat := fun x => x) : f 0 = f 0 := by rfl
""")
        self.freeze()
        hits = self.call("declarations", "Hermite", "by")["hits"]
        self.assertEqual({r["spelling"]: r["raw_type"] for r in hits}, {
            "byEquations": None, "byFields": None,
            "byTerm": "(f : Nat → Nat := fun x => x) : f 0 = f 0",
        })

    def test_declaration_continuation_binds_search_and_scope(self):
        first = self.call("declarations", "Hermite", "e", "--limit", "1")
        self.call("declarations", "Hermite", "e", "--offset", "1", reject="snapshot")
        self.assertEqual(first["next_offset"], 1)
        token = first["snapshot"]["token"]
        self.call("declarations", "Hermite", "er", "--offset", "1", "--snapshot", token, reject="snapshot")
        self.call("declarations", "Hermite", "e", "--snapshot", token,
                  "--module", "LeanPool.Hermite.Basic", reject="snapshot")
        self.call("declarations", "Hermite", "e", "--offset", "2", "--snapshot", token, reject="offset")
        last = self.call("declarations", "Hermite", "e", "--offset", "1", "--snapshot", token)
        self.assertEqual(first["snapshot"], last["snapshot"])
        self.assertIsNone(last["next_offset"])
        self.assertEqual(first["hits"] + last["hits"], self.call("declarations", "Hermite", "e")["hits"])

    def test_sparse_title_swap_invalidates_page_even_when_counts_match(self):
        rows = ""
        for name in ("A", "Z"):
            rows += f"  LeanPool/{name} https://github.com/Example/Source\n"
            folder = self.path / "LeanPool" / name
            folder.mkdir()
            (folder / "formalization.yaml").write_text(CARD)
            folder.with_suffix(".lean").write_text("-- entry\n")
        (self.path / "NOTICE").write_text(NOTICE.replace("Additional upstream", rows + "Additional upstream"))
        self.freeze()
        a, z = ("LeanPool/" + name + "/formalization.yaml" for name in ("A", "Z"))
        self.git("update-index", "--skip-worktree", z)
        (self.path / z).unlink()
        first = self.call("projects", "spectral", "--limit", "1")
        token = first["snapshot"]["token"]
        self.assertEqual(first["hits"][0]["project"], "A")
        next_page = self.call("projects", "spectral", "--offset", "1", "--snapshot", token)
        self.assertEqual(next_page["hits"][0]["project"], "Hermite")
        (self.path / z).write_text(CARD)
        self.git("update-index", "--no-skip-worktree", z)
        self.git("update-index", "--skip-worktree", a)
        (self.path / a).unlink()
        current = self.call("projects", "spectral")
        self.assertEqual([r["project"] for r in current["hits"]], ["Hermite", "Z"])
        self.assertEqual(first["total"], current["total"])
        for field in ("commit", "local_cards"):
            self.assertEqual(first["snapshot"][field], current["snapshot"][field])
        self.assertNotEqual(token, current["snapshot"]["token"])
        self.call("projects", "spectral", "--offset", "1", "--snapshot", token, reject="snapshot")

    def test_no_checkout_programs_executed(self):
        script = self.path / "git"
        script.write_text("#!/bin/sh\n: > ../executed\nexit 1\n")
        script.chmod(0o700)
        (self.path / "json.py").write_text("open('../imported', 'w')\n")
        self.git("config", "core.fsmonitor", "./git")
        self.git("config", "filter.pretend.clean", "./git")
        (self.path / ".gitattributes").write_text("*.lean filter=pretend\n")
        self.assertEqual(self.call("declarations", "Hermite", "helper")["total"], 1)

    def test_dirty_index_untracked_and_links(self):
        extra = self.source.with_name("Extra.lean")
        extra.write_text("theorem wrong : False := by contradiction\n")
        self.call("declarations", "Hermite", "wrong", reject="untracked")
        extra.unlink()
        self.source.write_text("theorem wrong : False := by contradiction\n")
        self.call("declarations", "Hermite", "wrong", reject="blob")
        self.git("add", "-A")
        self.source.write_text(SOURCE)
        self.call("declarations", "Hermite", "wrong", reject="index")
        self.git("add", "-A")
        self.source.unlink()
        self.source.symlink_to(self.support)
        self.call("declarations", "Hermite", "helper", reject="links")

    def test_ambiguous_names_and_upstream_identity(self):
        self.support.write_text("theorem preserve : True := by trivial\n")
        self.freeze()
        self.call("declarations", "Hermite", "preserve", reject="Disambiguate")
        result = self.call("declarations", "Hermite", "preserve", "--module", "LeanPool.Hermite.Basic")
        self.assertEqual(result["total"], 1)
        self.card.write_text(CARD + "  id: https://github.com/Example/Source/tree/" + "2" * 40 + "\n")
        self.freeze()
        self.call("projects", "Hermite", reject="conflicting")

    def test_duplicate_and_missing_identity(self):
        notice = self.path / "NOTICE"
        duplicate = "  LeanPool/Hermite https://github.com/B/C\nAdditional upstream"
        notice.write_text(NOTICE.replace("Additional upstream", duplicate))
        self.freeze()
        self.call("projects", "Hermite", reject="NOTICE:4")
        notice.write_text(NOTICE.replace("Hermite", "Other"))
        self.freeze()
        self.call("projects", "Hermite", reject="Reconcile")

    def test_corrupt_loose_object_despite_clean_working_bytes(self):
        oid = object_id("blob", SOURCE.encode())[0]
        _, altered = object_id("blob", b"an unrelated blob")
        target = self.path / ".git/objects" / oid[:2] / oid[2:]
        target.unlink()
        target.write_bytes(altered)
        self.call("declarations", "Hermite", "preserve", reject="object")

    def test_missing_file_license_and_bad_comment(self):
        hit, = self.call("declarations", "Hermite", "helper")["hits"]
        self.assertEqual(hit["header_license_signals"], [])
        self.assertIsNone(hit["file_license"])
        self.source.write_text(SOURCE + "/- never closed\n")
        self.freeze()
        self.call("declarations", "Hermite", "preserve", reject="comment")

    def test_sparse_is_distinct_from_no_matches(self):
        for path in [self.source, self.card]:
            self.git("update-index", "--skip-worktree", str(path.relative_to(self.path)))
            path.unlink()
        result = self.call("projects", "Hermite")
        self.assertEqual(result["snapshot"]["local_cards"], 0)
        self.assertFalse(result["hits"][0]["card_local"])
        self.call("declarations", "Hermite", "preserve", reject="sparse source")

    def test_missing_promisor_blob_has_no_network_fallback(self):
        self.git("config", "remote.origin.url", "ext::sh -c touch% dangerous")
        self.git("config", "remote.origin.promisor", "true")
        oid = object_id("blob", SOURCE.encode())[0]
        (self.path / ".git/objects" / oid[:2] / oid[2:]).unlink()
        self.call("declarations", "Hermite", "preserve", reject="object")


if __name__ == "__main__":
    unittest.main()
