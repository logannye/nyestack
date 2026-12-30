"""Offline controls for the hosted extraction. No compiler or translator runs here."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parent / "relax/verify.py"


def load(script):
    spec = importlib.util.spec_from_file_location("relax_extraction", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return sha(data)


class Extraction(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.stage = self.root / "model"
        self.tools = self.root / "tools"
        self.here = self.root / "tests/relax"
        self.script = self.here / "verify.py"
        source = load(SCRIPT)
        self.policy = source.inputs()
        self.rust = self.policy["rust"]
        self.tr = self.policy["translator"]
        self.toolchain = self.rust["toolchain"]
        self.sysroot = self.root / ".rustup/toolchains" / (self.toolchain + "-" + self.rust["target"])
        self.env = {
            "HOME": str(self.root), "RUNNER_TEMP": str(self.root), "RUSTUP_TOOLCHAIN": self.toolchain,
            "GITHUB_WORKSPACE": str(self.root),
            "GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted",
            "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64", "GITHUB_REPOSITORY": "example/repo",
            "GITHUB_SHA": "f" * 40, "GITHUB_RUN_ID": "7", "GITHUB_RUN_ATTEMPT": "1",
        }
        for name in self.policy["sources"]:
            write(self.here / name, (source.HERE / name).read_bytes())
        write(self.root / source.LOCK.relative_to(source.HERE.parents[1]), source.LOCK.read_bytes())
        for root, files in ((self.tools, self.tr["files"]), (self.sysroot, self.rust["files"])):
            for name in files:
                files[name] = write(root / name, name.encode())
        self.policy["binaries"] = {name: sha(name.encode()) for name in ("librelax.rlib", "test")}
        self.reports = {
            name: (f"release: {self.rust['version']}\nhost: {self.rust['target']}\n"
                   f"commit-hash: {self.rust[name]}\n").encode() for name in ("rustc", "cargo")
        }
        self.rust["versions"] = {name: sha(report) for name, report in self.reports.items()}
        self.llbc = json.dumps({
            "charon_version": self.tr["charon_version"],
            "translated": {
                "crate_name": "relax", "preset": "Aeneas", "runtime_checks": {"overflow_checks": True},
                "target_information": [{"key": self.rust["target"]}],
                "files": [{"crate_name": "relax", "name": {"Local": "src/lib.rs"},
                           "contents": (source.HERE / "src/lib.rs").read_text()}],
            },
        }).encode()
        self.policy["artifacts"] = {"relax.llbc": sha(self.llbc), "Relax.lean": sha(b"fixture")}
        # Only the private copy accepts fixture pins. Production has no override.
        fixture = write(self.here / "pins.json", json.dumps(self.policy).encode())
        self.script.write_text(SCRIPT.read_text().replace(source.PINS_SHA256, fixture))
        self.v = load(self.script)
        self.outcome = b"test compare_widened ... ok\n1 passed; 0 failed; 0 ignored"

    def fake(self, cwd, env, exe, *args):
        if args == ("-Vv",):
            return self.reports[exe.name]
        if args == ("version",):
            return f"{self.tr['charon_version']} ({self.tr['charon']})".encode()
        if args == ("toolchain-version",):
            return self.toolchain.encode()
        if args == ("toolchain-path",):
            return bytes(self.sysroot)
        if args == ("-version",):
            return ("aeneas " + self.tr["tag"]).encode()
        if exe.name == "rustc":
            self.assertEqual(args[-2], "-o")
            self.assertEqual(cwd, self.here)
            self.assertEqual(args[-1], self.root / ("test" if "--test" in args else "librelax.rlib"))
            write(args[-1], args[-1].name.encode())
        elif exe.name == "test":
            self.assertEqual(args[:2], ("--exact", "compare_widened"))
            return self.outcome
        elif args == ("cargo", "--preset=aeneas"):
            self.assertNotEqual(cwd, self.here)
            self.assertEqual((cwd / "src/lib.rs").read_bytes(), (self.here / "src/lib.rs").read_bytes())
            write(cwd / "relax.llbc", self.llbc)
        elif args == ("-backend", "lean", "relax.llbc"):
            write(cwd / "Relax.lean", b"fixture")
        else:
            self.fail("unexpected command")
        return b""

    def extract(self):
        with patch.dict(os.environ, self.env, clear=True), patch.object(self.v, "command", self.fake):
            return self.v.extract(self.tools, self.stage)

    def cli(self, *args, env=None, error=None):
        proc = subprocess.run([sys.executable, "-IB", self.script, *args],
                              env=env or {"PATH": os.defpath}, timeout=15, capture_output=True, text=True)
        if error is None:
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertFalse(proc.stdout)
        self.assertIn("NYE-RELAX-01", proc.stderr)
        self.assertIn(error, proc.stderr)

    def test_replay_and_attempt(self):
        expected = self.extract()
        self.assertEqual(expected["test"], {"name": "compare_widened", "passed": True, "cases": 686})
        self.assertEqual(self.cli("verify", self.stage), expected)
        self.assertEqual(self.cli("verify", self.stage, env=self.env), expected)
        self.cli("verify", self.stage, env={**self.env, "GITHUB_RUN_ATTEMPT": "2"}, error="receipt.json")
        self.cli("verify", self.stage, env={**self.env, "GITHUB_SHA": "b" * 40}, error="receipt.json")
        self.cli("extract", self.tools, self.stage, error="hosted Linux")
        with self.assertRaisesRegex(ValueError, "empty output"):
            self.extract()

    def test_source_and_pin_drift(self):
        self.extract()
        for name in ("src/lib.rs", "check.rs", "Cargo.toml", "pins.json"):
            with self.subTest(name=name):
                path = self.here / name
                old = path.read_bytes()
                write(path, old.replace(b"checked_add", b"wrapping_add") if name.endswith("lib.rs") else old + b" ")
                self.cli("verify", self.stage, error=name)
                write(path, old)
        self.cli("verify", self.stage)

    def test_raw_bytes_and_closed_inventory(self):
        self.extract()
        for name in ("relax.llbc", "Relax.lean", "receipt.json"):
            path = self.stage / name
            old = path.read_bytes()
            write(path, old + b" ")
            self.cli("verify", self.stage, error=name)
            write(path, old)
        lean = self.stage / "Relax.lean"
        lean.rename(self.root / "original")
        self.cli("verify", self.stage, error="stage")
        lean.symlink_to(self.root / "original")
        self.cli("verify", self.stage, error="Relax.lean")
        lean.unlink()
        (self.root / "original").rename(lean)
        write(self.stage / "extra.lean", b"")
        self.cli("verify", self.stage, error="stage")

    def test_receipt_drift(self):
        real = self.extract()
        for field in ("sources", "rust", "translator", "binaries", "artifacts", "test", "required_backend"):
            with self.subTest(field=field):
                write(self.stage / "receipt.json", self.v.encode({**real, field: {}}))
                self.cli("verify", self.stage, error="receipt.json")
        write(self.stage / "receipt.json", b'{"run":null}')
        self.cli("verify", self.stage, error="invalid run")

    def test_binary_identity_before_use(self):
        for root, files in ((self.tools, self.tr["files"]), (self.sysroot, self.rust["files"])):
            for name in files:
                with self.subTest(name=name):
                    write(root / name, b"wrong")
                    with self.assertRaisesRegex(ValueError, name):
                        self.extract()
                    write(root / name, name.encode())
        self.extract()

    def test_changed_versions_and_compiled_bytes(self):
        original = self.reports["cargo"]
        self.reports["cargo"] = original + b"extra\n"
        with self.assertRaisesRegex(ValueError, "cargo: unexpected verbose version"):
            self.extract()
        self.reports["cargo"] = original
        self.tr["charon"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "charon: version"):
            self.extract()
        self.tr["charon"] = self.v.pins()["translator"]["charon"]

        def changed(cwd, env, exe, *args):
            self.assertNotEqual(exe.name, "test")
            result = self.fake(cwd, env, exe, *args)
            if exe.name == "rustc" and "--test" in args:
                write(args[-1], b"substituted")
            return result

        with patch.dict(os.environ, self.env, clear=True), patch.object(self.v, "command", changed):
            with self.assertRaisesRegex(ValueError, "test: SHA-256"):
                self.v.extract(self.tools, self.stage)
        self.assertFalse((self.stage / "receipt.json").exists())

    def test_no_test_is_not_a_pass(self):
        self.outcome = b"test result: ok. 0 passed; 0 failed; 0 ignored"
        with self.assertRaisesRegex(ValueError, "check.rs"):
            self.extract()
        self.assertFalse((self.stage / "receipt.json").exists())

    def test_wrong_workspace_and_stale_binary(self):
        with patch.dict(self.env, GITHUB_WORKSPACE=str(self.root / "other")):
            with self.assertRaisesRegex(ValueError, "original workspace"):
                self.extract()
        stale = self.root / "test"
        write(stale, b"existing")
        with self.assertRaisesRegex(ValueError, "fresh librelax"):
            self.extract()
        self.assertEqual(stale.read_bytes(), b"existing")

    def test_external_model_drift(self):
        root = self.root / "backend"
        backend = self.policy["backend"]
        flake = {"nodes": {"charon": {"locked": {"rev": self.tr["charon"]}}}}
        model = "backends/lean/Aeneas/Std/Scalar/CheckedOps/Add.lean"
        files = {"charon-pin": self.tr["charon"], "flake.lock": json.dumps(flake),
                 "backends/lean/lean-toolchain": backend["lean"], model: "checked"}
        backend["files"] = {name: write(root / name, data.encode()) for name, data in files.items()}
        tree = {name.split("lean/", 1)[1]: h for name, h in backend["files"].items() if "lean/" in name}
        backend["lean_tree_sha256"] = sha(self.v.encode(tree))
        with patch.object(self.v, "inputs", return_value=self.policy), patch.object(Path, "exists", return_value=True), \
                patch.object(subprocess, "check_output", return_value=backend["revision"].encode()):
            self.assertEqual(self.v.verify_backend(root), backend)
            self.tr["charon"] = "0" * 40
            with self.assertRaisesRegex(ValueError, "charon-pin"):
                self.v.verify_backend(root)
            self.tr["charon"] = backend["charon"]
            write(root / model, b"wrapping")
            with self.assertRaisesRegex(ValueError, "CheckedOps/Add.lean"):
                self.v.verify_backend(root)


if __name__ == "__main__":
    unittest.main()
