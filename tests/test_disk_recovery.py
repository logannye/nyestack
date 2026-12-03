"""Verify disk triage and reclamation using disposable files, never actual user caches."""

import fcntl
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest import mock


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/recover-disk-space/scripts"
MIB = 1024 ** 2
GIB = 1024 ** 3


def local_module(name):
    """Load one bundled helper to inject unavailable OS conditions without touching real state."""
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FixtureCase(unittest.TestCase):
    """Give the two command-line helpers a private home, working directory, and store."""

    def setUp(self):
        """Resolve temp aliases on macOS so the fixture itself has no symlink ancestors."""
        arena = tempfile.TemporaryDirectory()
        self.addCleanup(arena.cleanup)
        self.root = Path(arena.name).resolve()
        self.home = self.root / "test-home"
        self.home.mkdir(mode=0o700)
        self.store = self.home / "released"
        self.work = self.home / "work"
        self.work.mkdir(mode=0o700)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=str(self.home), XDG_STATE_HOME=str(self.home))

    def cli(self, program, *args):
        """Invoke the public CLI with a bounded timeout and local-only fixture arguments."""
        return subprocess.run([sys.executable, "-B", str(SCRIPTS / program), *map(str, args)],
                              cwd=self.work, env=self.env, text=True, capture_output=True, timeout=15)

    def report(self, process):
        """Require a successful machine-readable result before inspecting its effects."""
        self.assertEqual(process.returncode, 0, (process.stderr, process.stdout))
        return json.loads(process.stdout)

    def allocated(self, path):
        """Calculate reported disk blocks independently of the helper's traversal."""
        return path.stat().st_blocks * 512


class ReclamationTests(FixtureCase):
    """Only explicitly released, unchanged payloads may disappear when space is low."""

    def reclaim(self, *args):
        """Limit every mutating operation in this suite to this test's private spool."""
        return self.cli("reclaim.py", "--store", self.store, *args)

    def make_payload(self, name="regenerable.bin"):
        """Write enough allocated random blocks to meet a one-MiB test threshold."""
        source = self.work / name
        source.write_bytes(os.urandom(2 * MIB))
        return source

    def stage(self, source):
        """Bind a producer's release to its returned ID and record the queued pathname."""
        if not shutil.which("lsof", path="/usr/sbin:/usr/bin:/sbin:/bin"):
            self.skipTest("successful production staging requires system lsof")
        result = self.report(self.reclaim("stage", source, "--reason", "completed disposable fixture"))
        self.assertEqual(result["status"], "staged")
        self.assertFalse(source.exists())
        payload = self.store / (result["id"] + ".payload")
        self.assertTrue(payload.exists())
        return result["id"], payload

    def under_pressure(self, *extra, min_mib=1):
        """Raise only this test store's watermarks instead of filling the machine's disk."""
        threshold = math.ceil(shutil.disk_usage(self.root).free / GIB) + 64
        return self.reclaim("check", "--low-gib", threshold, "--recover-gib", threshold + 64,
                            "--min-mib", min_mib, *extra)

    def test_dry_run_then_pressure_reclaim_preserves_unreleased_artifacts(self):
        """A disposable file becomes eligible only after explicit staging and apply."""
        source = self.make_payload()
        expected_blocks = self.allocated(source)
        asset = self.make_payload("unique-download.bin")
        canary = asset.read_bytes()
        item, queued = self.stage(source)
        orphan = self.store / ("0" * 32 + ".payload")
        orphan.write_bytes(b"never registered, must survive")
        dry = self.report(self.under_pressure())
        self.assertEqual(dry["status"], "dry_run")
        self.assertEqual(dry["deleted"], [])
        self.assertIn(item, [x["id"] for x in dry["candidates"]])
        self.assertTrue(queued.exists())
        applied = self.report(self.under_pressure("--apply"))
        self.assertEqual([x["id"] for x in applied["deleted"]], [item])
        self.assertEqual(applied["deleted"][0]["allocated_bytes"], expected_blocks)
        self.assertFalse(queued.exists())
        self.assertEqual(asset.read_bytes(), canary)
        self.assertEqual(orphan.read_bytes(), b"never registered, must survive")
        for k in ("available_before_bytes", "available_after_bytes"):
            self.assertGreaterEqual(applied[k], 0)
        self.assertEqual(self.report(self.under_pressure("--apply"))["deleted"], [])

    def test_healthy_volume_and_small_files_are_not_collected(self):
        """An apply flag does not waive the pressure gate or minimum allocation."""
        _, payload = self.stage(self.make_payload())
        if shutil.disk_usage(self.root).free < 2 * GIB:
            self.skipTest("healthy control needs two GiB free")
        r = self.report(self.reclaim("check", "--apply", "--warning", "--volume", self.work,
                                     "--min-mib", "1", "--low-gib", "1",
                                     "--recover-gib", "2"))
        self.assertEqual(r["status"], "healthy")
        self.assertEqual(r["deleted"], [])
        self.assertTrue(payload.exists())
        below_size = self.report(self.under_pressure("--apply", min_mib=64))
        self.assertEqual(below_size["deleted"], [])
        self.assertTrue(payload.exists())

    def test_warning_requires_matching_volume_and_can_recover_between_thresholds(self):
        """A confirmed warning can start recovery above the low mark only on its identified device."""
        item, queued = self.stage(self.make_payload())
        for args in ((), ("--volume", self.root / "missing-mount")):
            refused = self.under_pressure("--apply", "--warning", *args)
            self.assertNotEqual(refused.returncode, 0)
            self.assertTrue(queued.exists())
        engine = local_module("reclaim")
        warned = self.root / "observed-volume"
        warned.mkdir()
        args = SimpleNamespace(low_gib=1, recover_gib=3, min_mib=1, apply=True, warning=True, volume=warned)
        stat = os.stat
        other_device = stat(self.store).st_dev + 1

        def with_other_volume(path, *stat_args, **kwargs):
            """Give the warned path a different synthetic device while keeping fixture metadata real."""
            if path == warned:
                return SimpleNamespace(st_dev=other_device)
            return stat(path, *stat_args, **kwargs)

        with engine.queue(self.store) as (store, fd), mock.patch.object(engine, "available", return_value=2 * GIB):
            with mock.patch.object(engine.os, "stat", side_effect=with_other_volume):
                with self.assertRaises(engine.Refused):
                    engine.check(store, fd, args)
            self.assertTrue(queued.exists())
            args.warning = False
            self.assertEqual(engine.check(store, fd, args)["deleted"], [])
            args.warning = True
            report = engine.check(store, fd, args)
        self.assertEqual([x["id"] for x in report["deleted"]], [item])
        self.assertFalse(queued.exists())

    def test_live_capacity_recovers_after_one_release_and_stops_cleanup(self):
        """Release the largest first and retain all remaining payloads once headroom returns."""
        source = self.make_payload("larger.bin")
        with source.open("ab") as handle:
            handle.write(os.urandom(MIB))
        largest_id, larger = self.stage(source)
        _, smaller = self.stage(self.make_payload("smaller.bin"))
        engine = local_module("reclaim")
        args = SimpleNamespace(low_gib=2, recover_gib=3, min_mib=1, apply=True, warning=False)

        def fake_available(fd):
            """Model returned space after the larger disposable object disappears."""
            return GIB if larger.exists() else 4 * GIB

        with engine.queue(self.store) as (store, fd), mock.patch.object(engine, "available", fake_available):
            report = engine.check(store, fd, args)
        self.assertEqual(report["status"], "recovered")
        self.assertEqual([x["id"] for x in report["deleted"]], [largest_id])
        self.assertEqual(report["available_before_bytes"], GIB)
        self.assertEqual(report["available_after_bytes"], 4 * GIB)
        self.assertTrue(smaller.is_file())

    def test_private_store_ownership_and_activity_tool_are_required(self):
        """A nonprivate or foreign-owned store and an unavailable activity probe must fail closed."""
        engine = local_module("reclaim")
        self.store.mkdir(mode=0o700)
        self.store.chmod(0o755)
        refused = self.under_pressure("--apply")
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(list(self.store.iterdir()), [])
        self.store.chmod(0o700)
        actual_uid = os.getuid()
        with mock.patch.object(engine.os, "getuid", return_value=actual_uid + 1):
            with self.assertRaises(engine.Refused):
                with engine.queue(self.store):
                    self.fail("collector accepted a foreign-owned store")
        source = self.make_payload()
        with mock.patch.object(engine.shutil, "which", return_value=None):
            with self.assertRaises(engine.Refused):
                engine.idle(source)
        self.assertTrue(source.is_file())

    def test_nested_mount_boundaries_refuse_release_or_collection(self):
        """Exercise escaped Linux bind mount paths and both gates without mounting any volume."""
        engine = local_module("reclaim")
        tree = self.work / "cached results"
        tree.mkdir()
        source = self.make_payload("cached results/output.bin")
        point = os.fsencode(tree / "linked tree").replace(b" ", br"\040")
        mountinfo = self.root / "mountinfo"
        mountinfo.write_bytes(b"24 1 0:2 / / rw - tmpfs tmpfs rw\n"
                              + b"63 24 0:2 /other " + point + b" rw - tmpfs tmpfs rw\n")
        self.assertTrue(engine.mounted_within(tree, mountinfo))
        self.assertFalse(engine.mounted_within(self.store, mountinfo))
        with engine.queue(self.store) as (store, fd):
            with mock.patch.object(engine, "mounted_within", return_value=True):
                with self.assertRaises(engine.Refused):
                    engine.stage(store, fd, SimpleNamespace(path=tree, reason="completed fixture"))
        self.assertTrue(source.exists())
        _, queued = self.stage(tree)
        args = SimpleNamespace(low_gib=2, recover_gib=3, min_mib=1, apply=True, warning=False)
        with engine.queue(self.store) as (store, fd), mock.patch.object(engine, "available", return_value=GIB):
            with mock.patch.object(engine, "mounted_within", return_value=True):
                report = engine.check(store, fd, args)
        self.assertEqual(report["deleted"], [])
        self.assertTrue((queued / source.name).is_file())

    def test_restore_refuses_clobber_and_returns_original_bytes(self):
        """Restoration must preserve a replacement at the original pathname."""
        src = self.make_payload()
        content = src.read_bytes()
        item, queued = self.stage(src)
        src.write_bytes(b"a new output in the old location")
        denied = self.reclaim("restore", item)
        self.assertNotEqual(denied.returncode, 0)
        self.assertEqual(src.read_bytes(), b"a new output in the old location")
        self.assertTrue(queued.exists())
        src.unlink()
        self.report(self.reclaim("restore", item))
        self.assertEqual(src.read_bytes(), content)
        self.assertFalse(queued.exists())

    def test_producer_or_consumer_holding_an_open_file_prevents_collection(self):
        """An open output handle blocks admission and an open spool handle blocks disposal."""
        src = self.make_payload()
        with src.open("rb"):
            refused = self.reclaim("stage", src, "--reason", "claimed idle while open")
            self.assertNotEqual(refused.returncode, 0)
            self.assertTrue(src.is_file())
        item, queued = self.stage(src)
        with queued.open("rb"):
            refused = self.report(self.under_pressure("--apply"))
            self.assertEqual(refused["deleted"], [])
            self.assertTrue(queued.is_file())
        result = self.report(self.under_pressure("--apply"))
        self.assertEqual([x["id"] for x in result["deleted"]], [item])

    def test_git_tracked_file_inside_repository_is_not_admitted(self):
        """Protect index-only and committed files even when the calling environment points elsewhere."""
        git = shutil.which("git")
        if not git:
            self.skipTest("this tracked-file fixture requires Git")
        project = self.work / "repo"
        project.mkdir()
        tracked = project / "source.py"
        tracked.write_bytes(b"pass\n")

        def run_git(*args):
            """Use repository-local fixture data and supply the minimal identity for a test commit."""
            subprocess.run([git, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                            "-c", "commit.gpgSign=false", *args], cwd=project, env=self.env,
                           check=True, capture_output=True)

        run_git("init", "-q")
        run_git("add", "--", tracked.name)
        alternate = project / tracked.name.upper()
        if alternate.exists() and alternate.samefile(tracked):
            # Default macOS volumes let either spelling reach the tracked inode.
            self.assertNotEqual(self.reclaim("stage", alternate, "--reason", "claimed scratch").returncode, 0)
            self.assertEqual(tracked.read_bytes(), b"pass\n")
        with mock.patch.dict(self.env, GIT_INDEX_FILE=str(self.root / "alternate-index")):
            self.assertNotEqual(self.reclaim("stage", tracked, "--reason", "claimed scratch").returncode, 0)
        run_git("commit", "-q", "-m", "fixture")
        run_git("rm", "--cached", "--", tracked.name)
        self.assertNotEqual(self.reclaim("stage", tracked, "--reason", "incorrectly untracked").returncode, 0)
        self.assertEqual(tracked.read_bytes(), b"pass\n")

    def test_modified_payload_or_unreadable_receipt_is_retained(self):
        """Fresh allocated bytes alone cannot substitute for a changed release identity."""
        _, changed = self.stage(self.make_payload("change.bin"))
        item, unverified = self.stage(self.make_payload("bad-receipt.bin"))
        with changed.open("ab") as f:
            f.write(b"producer activity after staging")
        (self.store / (item + ".receipt.json")).write_bytes(b"{interrupted")
        result = self.report(self.under_pressure("--apply"))
        self.assertEqual(result["deleted"], [])
        self.assertTrue(changed.exists())
        self.assertTrue(unverified.exists())

    def test_link_substitution_after_release_preserves_the_canary(self):
        """A queued pathname replaced by a link cannot transfer cleanup authority to its target."""
        _, queued = self.stage(self.make_payload())
        previous = queued.with_suffix(".retained")
        queued.rename(previous)
        canary = self.make_payload("unique-input.bin")
        original = canary.read_bytes()
        queued.symlink_to(canary)
        result = self.report(self.under_pressure("--apply"))
        self.assertEqual(result["deleted"], [])
        self.assertTrue(queued.is_symlink())
        self.assertEqual(canary.read_bytes(), original)
        self.assertTrue(previous.is_file())

    def test_concurrent_check_cannot_collect_another_owners_queue(self):
        """A held coordination lock must prevent a second collector entering apply."""
        _, queued = self.stage(self.make_payload())
        with (self.store / ".lock").open("rb") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertNotEqual(self.under_pressure("--apply").returncode, 0)
            self.assertTrue(queued.exists())
        result = self.report(self.under_pressure("--apply"))
        self.assertEqual(len(result["deleted"]), 1)

    def test_interrupted_directory_collection_reports_partial_loss_and_keeps_remainder(self):
        """Simulate an OS failure mid-tree and verify that a later pass retains the changed tree."""
        tree = self.work / "retired"
        tree.mkdir()
        for name in ("a.bin", "b.bin"):
            self.make_payload("retired/" + name)
        item, queued = self.stage(tree)
        engine = local_module("reclaim")
        args = SimpleNamespace(low_gib=2, recover_gib=3, min_mib=1, apply=True, warning=False)
        unlink = os.unlink
        removed = []

        def fail_after_first_child(name, *, dir_fd):
            """Use a real fixture unlink once, then simulate a filesystem refusing the next entry."""
            if removed:
                raise OSError("simulated I/O failure")
            unlink(name, dir_fd=dir_fd)
            removed.append(name)

        with engine.queue(self.store) as (store, fd), mock.patch.object(engine, "available", return_value=GIB):
            with mock.patch.object(engine.os, "unlink", side_effect=fail_after_first_child):
                partial = engine.check(store, fd, args)
            retry = engine.check(store, fd, args)
        self.assertEqual(partial["deleted"], [])
        row = next(x for x in partial["skipped"] if x.get("id") == item)
        self.assertTrue(row["partially_consumed"])
        self.assertEqual(row["removed_entries"], 1)
        self.assertEqual(retry["deleted"], [])
        self.assertEqual(len(list(queued.iterdir())), 1)

    def test_directory_requires_safe_tree_and_preserves_other_paths(self):
        """Reject protected project roots and link-bearing trees; collect a sealed plain tree."""
        protected = self.work / "project"
        protected.mkdir()
        (protected / ".GiT").mkdir()
        self.assertNotEqual(self.reclaim("stage", protected, "--reason", "fixture").returncode, 0)
        self.assertTrue((protected / ".GiT").is_dir())
        for variant in ("carGO.tomL", ".EnV.production"):
            path = (self.work / variant)
            path.write_bytes(b"retained configuration")
            self.assertNotEqual(self.reclaim("stage", path, "--reason", "fixture").returncode, 0)
            self.assertEqual(path.read_bytes(), b"retained configuration")
        private = self.work / ".SsH"
        private.mkdir()
        forbidden_store = private / "queue"
        self.assertNotEqual(self.cli("reclaim.py", "--store", forbidden_store, "check").returncode, 0)
        self.assertFalse(forbidden_store.exists())
        real = self.make_payload("protected.bin")
        unsafe = self.work / "uncertain"
        unsafe.mkdir()
        (unsafe / "outside-link").symlink_to(real)
        self.assertNotEqual(self.reclaim("stage", unsafe, "--reason", "fixture").returncode, 0)
        self.assertTrue((unsafe / "outside-link").is_symlink())
        hard = self.work / "same-inode"
        os.link(real, hard)
        self.assertNotEqual(self.reclaim("stage", hard, "--reason", "fixture").returncode, 0)
        self.assertEqual(real.stat().st_ino, hard.stat().st_ino)
        tree = self.work / "completed-build"
        tree.mkdir(mode=0o700)
        self.make_payload("completed-build/result.bin")
        item, queued = self.stage(tree)
        self.assertTrue((queued / "result.bin").is_file())
        result = self.report(self.under_pressure("--apply"))
        self.assertEqual([x["id"] for x in result["deleted"]], [item])
        self.assertTrue(real.exists())
        self.assertFalse(queued.exists())


class DiagnosisTests(FixtureCase):
    """Separate allocated storage and growth from logical size and recency clues."""

    def diagnose(self, *args):
        """Collect read-only inventory from this fixture on its actual volume."""
        return self.report(self.cli("diagnose.py", "--volume", self.root, self.work, *args))

    def test_recent_rust_growth_is_distinguished_from_old_or_sparse_files(self):
        """Check allocated bytes, sparse size, modification window and genuine snapshot delta."""
        build = self.work / "example/target/debug/incremental"
        build.mkdir(parents=True)
        old = build / "old.o"
        old.write_bytes(os.urandom(128 * 1024))
        days_ago = time.time() - 8 * 86400
        os.utime(old, (days_ago, days_ago))
        sparse = self.work / "old.zip"
        with sparse.open("wb") as f:
            f.seek(8 * MIB)
            f.write(b"X")
        os.utime(sparse, (days_ago, days_ago))
        snapshot = self.root / "prior.json"
        before = self.diagnose("--recent-hours", "24")
        self.assertIsNone(before["growth"])
        snapshot.write_text(json.dumps(before), encoding="utf-8")
        fresh = build / "new.o"
        fresh.write_bytes(os.urandom(192 * 1024))
        outside = self.root / "unaligned-canary"
        outside.write_bytes(os.urandom(64 * 1024))
        (self.work / "alias").symlink_to(outside)
        report = self.diagnose("--recent-hours", "24", "--previous", snapshot)
        rust = report["categories"]["rust-target"]
        self.assertEqual(rust["allocated_bytes"], self.allocated(old) + self.allocated(fresh))
        self.assertEqual(rust["recent_allocated_bytes"], self.allocated(fresh))
        self.assertEqual(rust["files"], 2)
        self.assertEqual(report["rust_layout_allocated_bytes"]["debug/incremental"], rust["allocated_bytes"])
        archive = report["categories"]["archive"]
        self.assertEqual(archive["logical_bytes"], sparse.stat().st_size)
        self.assertEqual(archive["allocated_bytes"], self.allocated(sparse))
        self.assertEqual(archive["recent_allocated_bytes"], 0)
        self.assertEqual(report["growth"]["rust-target"], self.allocated(fresh))
        self.assertGreaterEqual(report["skipped"]["symlinks"], 1)
        self.assertTrue(outside.exists())

    def test_shared_links_overlaps_and_private_names_do_not_inflate_attribution(self):
        """A multiply linked file has one shared allocation and protected subtrees stay out."""
        build = self.work / "target/release"
        build.mkdir(parents=True)
        original = build / "sample.o"
        original.write_bytes(os.urandom(128 * 1024))
        os.link(original, self.work / "elsewhere.bin")
        private = self.work / ".SsH"
        private.mkdir()
        (private / "fixture-secret").write_bytes(os.urandom(32 * 1024))
        (self.work / ".eNv.local").write_bytes(b"test configuration")
        report = self.diagnose(build)
        shared = report["categories"]["shared-hardlinks"]
        self.assertEqual(shared["files"], 1)
        self.assertEqual(shared["allocated_bytes"], self.allocated(original))
        self.assertEqual(set(report["categories"]), {"shared-hardlinks"})
        self.assertEqual(report["skipped"]["hardlink_aliases"], 1)
        self.assertGreaterEqual(report["skipped"]["excluded"], 2)
        self.assertGreaterEqual(report["skipped"]["overlapping_directories"], 1)

    def test_scan_budget_marks_incomplete(self):
        """An incomplete baseline cannot support a future report of measured growth."""
        for i in range(7):
            (self.work / f"ordinary-{i}.txt").write_text("fixture", encoding="utf-8")
        report = self.diagnose("--max-entries", "2")
        self.assertFalse(report["complete"])
        self.assertLessEqual(report["visited_entries"], 2)
        snapshot = self.root / "truncated-baseline.json"
        snapshot.write_text(json.dumps(report), encoding="utf-8")
        full = self.diagnose("--previous", snapshot)
        self.assertTrue(full["complete"])
        self.assertIsNone(full["growth"])


if __name__ == "__main__":
    unittest.main()
