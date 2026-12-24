"""Challenge source identity, proof reuse, compiler trust and the held-out consumer."""

from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "examples/verification/assurance"
CLI = ROOT / "skills/engineering-mode/scripts/assurance.py"
CHECK = run_path(str(HERE / "check.py"))
API, PROFILES = CHECK["CAT"], CHECK["PROFILES"]
GUIDE = run_path(str(HERE / "guide.py"))
EE, TRIAL = CHECK["ENGINE"], CHECK["TRIAL"]
DATA = API["catalog"]()
TARGETS = run_path(str(CLI.with_name("formal.py")))["disk_registry"]()[0]
LAW = "NyeStack.CNF.Resolution.sound"


def run(*args, success=True):
    result = subprocess.run([sys.executable, "-IB", CLI, *args], capture_output=True, text=True,
                            timeout=20, cwd=HERE)
    if result.returncode != int(not success):
        raise AssertionError(result.stderr or result.stdout)
    return json.loads(result.stdout) if success else result.stderr


class CatalogTests(unittest.TestCase):
    def test_roster_sources_and_rendered_links(self):
        files = API["verify"](DATA, ROOT)
        self.assertEqual(len(files), 42)
        self.assertEqual(len(DATA["declarations"]), 204)
        self.assertEqual(len(DATA["entries"]), 34)
        self.assertEqual([k for k, row in DATA["entries"].items() if row["role"] == "transfer"], [TRIAL["SKILL"]])
        text = GUIDE["render"](DATA)
        self.assertEqual((HERE / "GuideMap.md").read_text(), text, "Regenerate GuideMap.md with guide.py")
        self.assertEqual(text.count("\n### "), 34)
        self.assertEqual(set(run("list")["guides"]), set(DATA["entries"]))
        self.assertEqual(run("verify", "--root", ROOT)["modules"], list(files))
        limited = deepcopy(DATA)
        limited["entries"].pop("verify-journey")
        with self.assertRaisesRegex(ValueError, "NYE-A2-09"):
            GUIDE["render"](limited)

    def test_exact_lookup_and_contract_identity(self):
        view = run("show", "solve-constraints")
        self.assertEqual(set(view["modules"]), {"BooleanProblem", "Resolution", "Capability"})
        self.assertIn(LAW, view["laws"])
        self.assertIn("Unsat", view["declarations"][LAW]["display"])
        contract = view.pop("contract_sha256")
        view.pop("scope")
        self.assertEqual(sha256(json.dumps(view, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                         contract)
        altered = deepcopy(DATA)
        altered["modules"]["PrefixCover"]["sha256"] = "c" * 64
        self.assertEqual(API["show"](altered, "solve-constraints")["contract_sha256"], contract)
        altered["modules"]["BooleanProblem"]["sha256"] = "d" * 64
        self.assertNotEqual(API["show"](altered, "solve-constraints")["contract_sha256"], contract)
        self.assertIn("NYE-A2-01", run("show", "missing", success=False))

    def test_separate_and_shared_providers(self):
        single = run("impact", "Resolution")
        self.assertEqual(single["paths"], {"Resolution": ["Resolution"],
                                          "TriangleRules": ["TriangleRules", "Resolution"]})
        self.assertIn("PrefixCover", single["outside"])
        self.assertNotIn("verify-exhaustive-search", single["recheck"])
        self.assertIn(LAW, single["recheck"]["solve-constraints"])
        common = run("impact", "BooleanProblem")
        self.assertEqual(common["paths"]["FreshConsumer"], ["FreshConsumer", "PrefixCover", "BooleanProblem"])
        self.assertIn("verify-exhaustive-search", common["recheck"])
        self.assertIn(TRIAL["SKILL"], common["recheck"])
        parallel = run("impact", "PrefixCover", "Resolution")["paths"]
        self.assertEqual(len(parallel["TriangleRules"]), 2)
        self.assertIn("unknown", run("impact", "unknown", success=False))

    def test_every_path_minimal_and_complement_closed(self):
        modules = DATA["modules"]
        for changed in modules:
            result = API["impact"](DATA, [changed])
            paths, other = result["paths"], set(result["outside"])
            self.assertEqual(set(paths) | other, set(modules))
            self.assertFalse(other & paths.keys())
            # Independent relaxation in the forward direction.
            dist = {k: (0 if k == changed else len(modules)) for k in modules}
            for _ in modules:
                for k, row in modules.items():
                    for n in row["imports"]:
                        dist[k] = min(dist[k], dist[n] + 1)
            for k, trace in paths.items():
                self.assertEqual((trace[0], trace[-1], len(trace) - 1), (k, changed, dist[k]))
                for child, parent in zip(trace, trace[1:]):
                    self.assertIn(parent, modules[child]["imports"])
            for k in other:
                self.assertTrue(set(modules[k]["imports"]) <= other)
                self.assertEqual(dist[k], len(modules))

    def test_inconsistent_catalog_is_held(self):
        for section, key, field, value in (
                ("entries", "solve-constraints", "laws", ["NyeStack.Cube.check"]),
                ("entries", "solve-constraints", "challenges", []),
                ("entries", "solve-constraints", "role", "approved"),
                ("modules", "TriangleRules", "imports", ["PrefixCover"]),
                ("modules", "Resolution", "path", "../Resolution.lean"),
                ("modules", "Resolution", "sha256", "0" * 64),
                ("declarations", LAW, "module", "PrefixCover"),
                ("declarations", LAW, "shape", "a" * 64),
                ("declarations", LAW, "engine", {"axioms": ["sorryAx"]}),
                ("declarations", LAW, "engine", {"type_sha256": "b" * 64}),
                ("declarations", LAW, "engine", {"shape": "b" * 64})):
            with self.subTest(key=key, field=field):
                x = deepcopy(DATA)
                x[section][key][field] = value
                with self.assertRaisesRegex(ValueError, "NYE-A2-01"):
                    API["validate"](x, TARGETS)
        with self.assertRaisesRegex(ValueError, "NYE-A2-01"):
            json.loads('{"shape":"old","shape":"new"}', object_pairs_hook=API["unique"])

    def test_no_following_links_or_stale_sources(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            paths = [row["path"] for row in DATA["modules"].values()]
            paths += ["skills/" + skill + "/SKILL.md" for skill in DATA["entries"]]
            for path in paths:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes((ROOT / path).read_bytes())
            API["verify"](DATA, root)
            for path in ("skills/solve-constraints/SKILL.md", API["BASE"] + "Resolution.lean"):
                p = root / path
                original = p.read_bytes()
                p.write_bytes(original + b" ")
                with self.assertRaisesRegex(ValueError, "reviewed bytes"):
                    API["verify"](DATA, root)
                p.unlink()
                p.symlink_to(ROOT / path)
                with self.assertRaisesRegex(ValueError, "redirect"):
                    API["verify"](DATA, root)
                p.unlink()
                p.write_bytes(original)
            (root / API["BASE"] / "Third.lean").write_text("import Resolution\n")
            with self.assertRaisesRegex(ValueError, "Third.lean"):
                API["verify"](DATA, root)


class TrustTests(unittest.TestCase):
    def test_checker_uses_the_selected_lean_before_ambient_tools(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            lean = root / "lean"
            lean.touch()
            info = f"Lean (version 4.29.1, commit {API['LEAN']}, Release)"
            with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, info)):
                with patch.dict(os.environ, {"PATH": str(root / "other")}):
                    tools = CHECK["Tools"](root, "4.29.1", lean)
            self.assertEqual(tools.checker, root / "leanchecker")
            self.assertEqual(tools.env["PATH"].split(os.pathsep)[0], str(root))

    def test_no_cross_compiler_trust_inheritance(self):
        pins = DATA["declarations"]
        names = {n.rsplit(".", 1)[-1] for n, pin in pins.items() if "shape" in pin["engine"]}
        self.assertEqual(names, {"replay", "check", "value", "run", "possible", "within"})
        for secondary, count, changes in ((False, 63, 0), (True, 62, 69)):
            actual = {n: dict(row, **(row["engine"] if secondary else {})) for n, row in pins.items()}
            summary = PROFILES["compare"](pins, actual, secondary)
            self.assertEqual((summary["axiom_free"], summary["other_axioms"]), (count, changes))
            with self.assertRaisesRegex(ValueError, "axioms"):
                PROFILES["compare"](pins, actual, not secondary)
            for key, wrong in (("shape", "a" * 64), ("type_sha256", "b" * 64), ("axioms", ["sorryAx"])):
                stale = {**actual, LAW: {**actual[LAW], key: wrong}}
                with self.assertRaisesRegex(ValueError, "NYE-A2-08"):
                    PROFILES["compare"](pins, stale, secondary)

    def test_signature_body_and_observer_coverage(self):
        log = f"@{LAW} : True\n'{LAW}' does not depend on any axioms\n"
        row = dict(name=LAW, kind="theorem", signature="True", body="")
        def read(r):
            return PROFILES["profile"](log, json.dumps(r), [LAW])[LAW]
        self.assertEqual(read(row)["type_sha256"], sha256(b"True").hexdigest())
        self.assertNotEqual(read(row)["shape"], read(dict(row, body="other"))["shape"])
        for text in ("", log + log, log + "trailing data"):
            with self.assertRaisesRegex(ValueError, "NYE-A2-08"):
                PROFILES["parse"](text, [LAW])

    def test_current_engine_clients_and_axioms(self):
        inputs = EE["clients"]()
        self.assertEqual(list(inputs), list(EE["PRIOR"] + EE["CLIENTS"]))
        self.assertEqual(len(inputs), 10)
        count = 0
        for name, raw in inputs.items():
            pin = EE["MANIFEST"]["clients"][name]
            self.assertEqual(sha256(raw).hexdigest(), pin["sha256"])
            expected = pin["declarations"]
            count += len(expected)
            lines = ["'" + k + "' " + ("depends on axioms: [" + ", ".join(v) + "]" if v
                                        else "does not depend on any axioms") for k, v in expected.items()]
            self.assertEqual(EE["audit"](name, "\n".join(lines)), expected)
            for bad in (lines[1:], lines + lines[:1]) if lines else (["'extra' depends on axioms: [sorryAx]"],):
                with self.assertRaisesRegex(ValueError, "NYE-A2-05"):
                    EE["audit"](name, "\n".join(bad))
        self.assertEqual(count, 43)
        with self.assertRaisesRegex(ValueError, "Phase 0 ZIP"):
            EE["package"](HERE / "game.json")

    def test_no_ambient_authority_or_overwrite(self):
        parse = CHECK["options"]
        args = ["--engine", "release.zip", "--history", "history", "--request", "request",
                "--fragment", "fragment", "--permit", "1", "0", "17", "--result", "out"]
        self.assertEqual(parse(args).permit, [1, 0, 17])
        for altered in (args[2:], args[:-2], args + ["--version", "4.29.1"],
                        args + ["--permit", "1", "0", "18"], args + ["--history=other"],
                        [*args[:-3], "-1", *args[-2:]], [*args[:-1], str(HERE / "Trial.md")]):
            with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
                parse(altered)

    def test_readback_uses_external_permit(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = HERE / "game.json"
            result = root / "reply"
            def invoke(folder, *args):
                self.assertEqual(args[:3], ("--run", "FileClient.lean", "receive"))
                ok = args[3:] == ("1", "0", "17")
                (folder / "result.status").write_text("accepted" if ok else "refused")
                if ok:
                    (folder / "result.bin").write_bytes(b"receipt")
            def receive(key):
                return EE["read_one"](root, invoke, source, source, source, [1, 0, key], result)
            with self.assertRaisesRegex(ValueError, "current proof"):
                receive(18)
            self.assertFalse(result.exists())
            r = receive(17)
            self.assertEqual(result.read_bytes(), b"receipt")
            self.assertEqual(result.stat().st_mode & 0o777, 0o600)
            self.assertEqual(r["sha256"], sha256(b"receipt").hexdigest())
            with self.assertRaises(FileExistsError):
                receive(17)

    def test_game_uses_the_full_menu(self):
        game = TRIAL["frozen"]()
        rows = list(TRIAL["expected"](game))
        with TemporaryDirectory() as tmp:
            outcome = TRIAL["compare"](Path(tmp), rows)
            self.assertEqual(len(outcome["profiles"]), 25)
            self.assertEqual(outcome["control"], "refuted")
            self.assertEqual([v["gains"] for v in outcome["profiles"] if v["profile"] == [1, 1]],
                             [[1, 1], [0, 0]])
            rows[-1][-1] += 1
            with self.assertRaisesRegex(ValueError, "FreshConsumer"):
                TRIAL["compare"](Path(tmp), rows)


if __name__ == "__main__":
    unittest.main()
