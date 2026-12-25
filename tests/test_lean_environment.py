"""Reject stale pins, split proof environments and substituted release members before replay."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/engineering-mode/scripts"
ENV = run_path(str(SCRIPTS / "lean_environment.py"))
POLICY = ENV["POLICY"]


class ReleaseTests(unittest.TestCase):
    def test_all_active_profiles_and_workflows(self):
        self.assertEqual(ENV["project"](ROOT)["external"], [])
        self.assertEqual(POLICY["toolchain"], "leanprover/lean4:v" + POLICY["version"])
        self.assertEqual(POLICY["imports"], ["Init", "Std", "Lean", "Lake"])
        self.assertEqual(POLICY["platforms"].keys(), set(ENV["PLATFORMS"].values()))
        for spec in POLICY["platforms"].values():
            self.assertEqual(spec["tools"].keys(), set(ENV["BINARIES"]))
            self.assertGreater(spec["members"], 10000)
        self.assertEqual(len(POLICY["optional"]["mathlib"]["packages"]), 8)
        self.assertEqual(run_path(str(SCRIPTS / "formal.py"))["LEAN"], ENV["COMMIT"])
        reader = run_path(str(SCRIPTS / "engine_io.py"))
        self.assertEqual(reader["TOOLCHAINS"], {ENV["VERSION"]: ENV["COMMIT"]})
        for field in ("LEAN", "ENGINE_LEAN"):
            self.assertEqual(run_path(str(SCRIPTS / "assurance.py"))[field], ENV["COMMIT"])

    def test_policy_bytes_and_toolchain_marker(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            lock = root / "lock"
            lock.write_bytes(ENV["LOCK"].read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "lock: NYE-LEAN-01"):
                ENV["load"](lock)
            for bad in ("stable", "nightly", POLICY["toolchain"] + "\nnightly"):
                (root / "lean-toolchain").write_text(bad + "\n")
                with self.assertRaisesRegex(ValueError, "lean-toolchain: NYE-LEAN-01"):
                    ENV["project"](root)

    def test_builder_must_verify_the_whole_distribution(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            tools = root / "bin"
            lib = root / "lib/lean"
            tools.mkdir()
            lib.mkdir(parents=True)
            files = [tools / name for name in ENV["BINARIES"]]
            files += [lib / ("Test" + suffix) for suffix in ENV["SUFFIXES"]]
            for path in files:
                path.write_bytes(path.name.encode())
            policy = deepcopy(POLICY)
            spec = policy["platforms"]["linux"]
            pins = {p.name: sha256(p.read_bytes()).hexdigest() for p in tools.iterdir()}
            manifest = {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}
            digest = sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            spec.update(tools=pins, runtime=digest, members=len(files))
            lean = tools / "lean"
            with patch.dict(ENV["verify"].__globals__, POLICY=policy), \
                    patch("platform.system", return_value="Linux"), patch("platform.machine", return_value="x86_64"):
                self.assertEqual(ENV["verify"](lean)["runtime"], digest)
                for path in files:
                    with self.subTest(path=path):
                        contents = path.read_bytes()
                        path.write_bytes(contents + b"x")
                        with self.assertRaisesRegex(ValueError, "NYE-LEAN-01"):
                            ENV["verify"](lean)
                        path.write_bytes(contents)
                extra = lib / "Other.olean"
                extra.write_bytes(b"x")
                with self.assertRaisesRegex(ValueError, "NYE-LEAN-01"):
                    ENV["verify"](lean)
                extra.unlink()
                extra.symlink_to(lib / "Test.olean")
                with self.assertRaisesRegex(ValueError, "without redirects"):
                    ENV["verify"](lean)

    def test_unsupported_platform_never_falls_back(self):
        with patch("platform.system", return_value="Unqualified"):
            with self.assertRaisesRegex(ValueError, "Qualify a distribution"):
                ENV["verify"](Path("/missing/bin/lean"))


if __name__ == "__main__":
    unittest.main()
