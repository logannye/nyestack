"""Exercise the installed startup-rule CLI in disposable Codex, Claude Code and project directories."""

import os
from pathlib import Path
import shutil
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "skills" / "engineering-mode"


class AdoptionTests(unittest.TestCase):
    """Prove round trips preserve existing instructions across previews, applies, upgrades and conflicts."""

    def setUp(self):
        """Copy the standalone skill out of its checkout so all invocations use the installed layout."""
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name) / "project with spaces"
        self.root.mkdir()
        self.home = self.root.parent / "home"
        self.home.mkdir()
        self.skill = self.home / ".agents" / "skills" / "engineering-mode"
        shutil.copytree(SOURCE, self.skill)
        self.script = self.skill / "scripts" / "adopt.py"
        self.rule = self.skill / "references" / "required-instructions.md"
        self.env = {**os.environ, "HOME": str(self.home), "PYTHONDONTWRITEBYTECODE": "1"}
        for name in ("CODEX_HOME", "CLAUDE_CONFIG_DIR"):
            self.env.pop(name, None)
        self.a, self.c = (self.root / n for n in ("AGENTS.md", "CLAUDE.md"))

    def cli(self, *args, code=0, personal=False):
        """Check the actual external command and return stdout/stderr for tests of diagnostics."""
        scope = ["--personal"] if personal else ["--root", str(self.root)]
        completed = subprocess.run([sys.executable, "-B", str(self.script), *args, *scope],
                                   text=True, capture_output=True, cwd=self.root.parent, env=self.env)
        self.assertEqual(completed.returncode, code, (args, completed.stderr))
        return completed

    def test_codex_only_respects_personal_and_project_scope(self):
        self.c.write_text("Keep project instructions.")
        self.cli("apply", "--codex-only")
        self.assertEqual(self.c.read_text(), "Keep project instructions.")
        self.assertIn(self.rule.read_bytes(), self.a.read_bytes())
        self.cli("remove", "--codex-only")
        self.assertFalse(self.a.exists())
        self.env["CLAUDE_CONFIG_DIR"] = str(self.c)
        override = self.home / ".codex" / "AGENTS.override.md"
        override.parent.mkdir()
        override.write_text("Custom instruction.")
        self.cli("apply", "--codex-only", personal=True)
        self.assertIn(self.rule.read_bytes(), override.read_bytes())
        self.cli("check", "--codex-only", personal=True)
        self.cli("remove", "--codex-only", personal=True)
        self.assertEqual(override.read_text(), "Custom instruction.")
        self.assertEqual(self.c.read_text(), "Keep project instructions.")

    def test_default_preview_then_install_and_remove(self):
        """A fresh project starts unchanged and can be reverted without leaving synthetic instruction files."""
        preview = self.cli()
        self.assertIn("@AGENTS.md", preview.stdout)
        self.assertFalse(self.a.exists() or self.c.exists())
        self.cli("check", code=1)
        self.cli("apply")
        self.assertIn(self.rule.read_bytes(), self.a.read_bytes())
        self.assertIn(b"\n@AGENTS.md\n", self.c.read_bytes())
        self.cli("check")
        before = (self.a.stat().st_mtime_ns, self.c.stat().st_mtime_ns)
        self.assertEqual(self.cli("apply").stdout, "")
        self.assertEqual(before, (self.a.stat().st_mtime_ns, self.c.stat().st_mtime_ns))
        self.cli("remove")
        self.cli("remove")
        self.assertFalse(self.a.exists() or self.c.exists())

    def test_preserve_bytes_modes_and_user_edits_after_adoption(self):
        """Restore CRLF, missing final newline and a later independent rule without altering file modes."""
        original = "# Maintainer\r\nKeep Ω in the Rust policy".encode()
        self.a.write_bytes(original)
        self.a.chmod(0o640)
        self.c.write_bytes(b"")  # Empty existing files must survive removal.
        self.cli("apply")
        self.assertEqual(stat.S_IMODE(self.a.stat().st_mode), 0o640)
        self.assertNotIn(b"\n", self.a.read_bytes().replace(b"\r\n", b""))
        self.c.write_bytes(self.c.read_bytes() + b"# Independently added rule\n")
        self.cli("remove")
        self.assertEqual(self.a.read_bytes(), original)
        self.assertEqual(stat.S_IMODE(self.a.stat().st_mode), 0o640)
        self.assertEqual(self.c.read_bytes(), b"# Independently added rule\n")
        self.c.write_bytes(b"")
        self.cli("apply")
        self.cli("remove")
        self.assertEqual(self.c.read_bytes(), b"")

    def test_upgrade_intact_region_but_refuse_a_manual_interior_edit(self):
        """A newer template updates an intact old region and preserves a later user's conflicting text."""
        self.a.write_text("Keep my rule.\n")
        self.cli("apply")
        self.rule.write_bytes(self.rule.read_bytes() + b"\nAdditional rule.\n")
        self.cli("check", code=1)
        self.cli("apply")
        self.assertIn(b"Additional rule.", self.a.read_bytes())
        self.c.write_bytes(self.c.read_bytes().replace(b"@AGENTS.md", b"@LOCAL.md"))
        pre = self.a.read_bytes(), self.c.read_bytes()
        self.cli("remove", code=2)
        self.cli("apply", code=2)
        self.assertEqual(pre, (self.a.read_bytes(), self.c.read_bytes()))

    def test_malformed_markers_in_second_target_leave_first_unwritten(self):
        """Preflight both client files before accepting a partial or duplicate ownership marker."""
        for content in (b"<!-- nyestack:required-begin v1 -->", b"<!-- nyestack:required-end -->\n" * 2):
            with self.subTest(content=content):
                self.c.write_bytes(content)
                self.cli("apply", code=2)
                self.assertEqual(self.c.read_bytes(), content)
                self.assertFalse(self.a.exists())

    def test_symlink_and_dangling_target_are_never_replaced(self):
        """Refuse both kinds of file links without changing a neighbor or partially writing the other client."""
        neighbor = self.root.parent / "neighbor"
        neighbor.write_bytes(b"Untouched\n")
        for target in (neighbor, self.root.parent / "missing"):
            with self.subTest(target=target):
                self.c.symlink_to(target)
                self.cli("apply", code=2)
                self.assertTrue(self.c.is_symlink())
                self.assertEqual(neighbor.read_bytes(), b"Untouched\n")
                self.assertFalse(self.a.exists())
                self.c.unlink()

    def test_research_rule_reaches_both_clients_and_project(self):
        """Installation must preserve the scope and both directions of the research workflow."""
        self.cli("apply", personal=True)
        self.cli("apply")
        for path in (self.home / ".codex/AGENTS.md", self.home / ".claude/CLAUDE.md", self.a):
            text = path.read_text()
            for term in ("computational and scientific research", "Unrelated routine work",
                         "machine-readable", "atlas.py", "typed application", "entry IDs",
                         "pending record", "Supersede or withdraw"):
                self.assertIn(term, text, f"{path} omits {term}. Restore the research rule and rerun adoption.")
        self.assertIn("@AGENTS.md", self.c.read_text())

    def test_personal_defaults_and_custom_homes(self):
        """Personal mode writes independent local rules, leaving project files and unrelated instructions alone."""
        codex, claude = self.home / ".codex", self.home / ".claude"
        for custom in (False, True):
            if custom:
                codex, claude = self.home / "custom-codex", self.home / "custom-claude"
                self.env.update(CODEX_HOME=str(codex), CLAUDE_CONFIG_DIR=str(claude))
            codex.mkdir()
            local = codex / "AGENTS.md"
            local.write_bytes(b"# Run native compilation on hosted CI.\n")
            self.cli("preview", personal=True)
            self.assertFalse(claude.exists())
            self.cli("apply", personal=True)
            self.cli("check", personal=True)
            for p in (local, claude / "CLAUDE.md"):
                self.assertIn(self.rule.read_bytes(), p.read_bytes())
            self.assertFalse(self.a.exists() or self.c.exists())
            self.cli("remove", personal=True)
            self.assertEqual(local.read_bytes(), b"# Run native compilation on hosted CI.\n")
            self.assertFalse((claude / "CLAUDE.md").exists())

    def test_upgrade_both_personal_clients_and_active_override(self):
        """Exercise an installed template update with different local instructions in all three files."""
        codex, claude = self.home / ".codex", self.home / ".claude"
        codex.mkdir()
        claude.mkdir()
        originals = {codex / "AGENTS.md": b"Use the pinned compiler.",
                     codex / "AGENTS.override.md": b"Keep builds on hosted CI.\r\n",
                     claude / "CLAUDE.md": b"Observe project access controls.\n"}
        for path, content in originals.items():
            path.write_bytes(content)
        current = self.rule.read_bytes()
        self.rule.write_bytes(b"Use the project's earlier verification policy.\n")
        self.cli("apply", personal=True)
        self.rule.write_bytes(current)
        self.cli("check", code=1, personal=True)
        self.cli("apply", personal=True)
        for path, original in originals.items():
            self.assertTrue(path.read_bytes().startswith(original))
            self.assertIn(current, path.read_bytes().replace(b"\r\n", b"\n"))
        self.assertEqual(self.cli("apply", personal=True).stdout, "")
        self.cli("check", personal=True)
        self.cli("remove", personal=True)
        self.assertEqual({path: path.read_bytes() for path in originals}, originals)

    def test_second_file_io_failure_restores_original_first_file(self):
        """A write error after preflight must not leave one client adopted and the other untouched."""
        before = b"Locally owned policy without a final newline"
        self.a.write_bytes(before)
        api = runpy.run_path(str(self.script))
        changes = api["plan"](self.root, False, False)
        original_replace = os.replace

        def replace_unless_claude(src, dest):
            """Model the failure at the second replace while permitting rollback of the first."""
            if Path(dest) == self.c.resolve():
                raise OSError("unavailable directory")
            return original_replace(src, dest)

        with patch.object(os, "replace", side_effect=replace_unless_claude):
            with self.assertRaisesRegex(OSError, "unavailable directory"):
                api["apply"](changes)
        self.assertEqual(self.a.read_bytes(), before)
        self.assertFalse(self.c.exists())
        self.assertEqual(list(self.root.glob(".nyestack-adopt-*")), [])

    def test_directory_symlink_and_active_codex_override(self):
        """An active override must include the rules without sacrificing the local override on removal."""
        overlay = self.root / "AGENTS.override.md"
        overlay.write_text("Keep the private nested build policy.\n")
        self.cli("apply")
        self.assertIn(self.rule.read_bytes(), overlay.read_bytes())
        self.cli("check")
        self.cli("remove")
        self.assertEqual(overlay.read_text(), "Keep the private nested build policy.\n")
        # A custom profile directory can itself be a link to an unrelated directory.
        (self.home / ".codex").symlink_to(self.root, target_is_directory=True)
        self.cli("apply", personal=True, code=2)
        self.assertFalse(self.a.exists())


if __name__ == "__main__":
    unittest.main()
