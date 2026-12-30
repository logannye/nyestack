"""Separate the optional receiving applications, their limits and exact replay inputs."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))
from engine_io import key, sha
import intake_models as models
from proof_catalog import Library
from proof_optional import dependencies


class TestProfiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = Library()
        cls.data = {k: models.policy(cls.lib, k)[0] for k in ("relax", "neural")}
        cls.captures = {k: models.table(cls.lib, f"model-{k}-receipt") for k in cls.data}
        cls.lib.recheck()

    def test_full_input_accounting(self):
        for kind, count, owners in [("relax", 274, {"aeneas", "extracted", "local"}),
                                    ("neural", 1187, {"torchlean", "floatlib", "leancert", "local"})]:
            data = self.data[kind]
            rows = data["modules"]
            self.assertEqual(len(rows), count)
            self.assertEqual({row[0] for row in rows.values()}, owners)
            self.assertEqual(self.captures[kind]["inputs"], key(data))
            self.assertEqual(models.verify(data, self.captures[kind]), key(self.captures[kind]))
            self.assertEqual(set(rows), dependencies(models.validate(data, kind), data["focus"]))
        rust = self.data["relax"]
        pins = (ROOT / "tests/relax/pins.json").read_bytes()
        self.assertEqual(rust["extraction"], sha(pins))
        self.assertEqual(rust["modules"]["Relax"][1], json.loads(pins)["artifacts"]["Relax.lean"])
        self.assertEqual(rust["modules"]["Aeneas.Tactic.Solver.Grind.Attribute"][2],
                         ["Lean.Meta.Tactic.Grind.Types", "Lean.Meta.Tactic.Grind.Attr"])

    def test_import_header(self):
        sample = (b"/- file /- nested -/ --/\nmodule\nprelude\n"
                  b"public import/- note -/Lean.Meta.Tactic.Grind.Types\n"
                  b"meta import\n Lean.Meta.Tactic.Grind.Attr -- imported\n"
                  b"public section\nimport NotADependency\n")
        self.assertEqual(models.import_lines(sample), ["Lean.Meta.Tactic.Grind.Types", "Lean.Meta.Tactic.Grind.Attr"])

    def test_public_isolation(self):
        for kind, q in [("relax", "C11"), ("neural", "C73")]:
            answer = json.loads(subprocess.check_output(
                [sys.executable, "-IB", SCRIPTS / "intake.py", "model", kind, "--source"], timeout=90))
            self.assertEqual(answer["question"], q)
            self.assertEqual(answer["authority"], "none")
            self.assertEqual(answer["status"], "separate receiving profile")
            self.assertIn(models.ROOTS[kind], answer["proofs"])
            self.assertEqual(answer["receipt"], key(self.captures[kind]))
            self.assertEqual(sha(answer["source"].encode()), self.captures[kind]["receiver"]["sha256"])
            self.assertEqual(len(answer["rejections"]), 2)
            self.assertNotIn(answer["module"], models.table(self.lib, "clients"))
            self.assertTrue(answer["limit"])

    def test_module_and_extraction_failures(self):
        for kind, data in self.data.items():
            focus = data["focus"]
            for mode in ("missing-import", "cycle", "extra-module", "wrong-profile", "license", "extraction"):
                with self.subTest(kind=kind, mode=mode):
                    altered = deepcopy(data)
                    rows = altered["modules"]
                    if mode == "missing-import":
                        rows[focus][2].append("NoSupplier.ThisModule")
                    elif mode == "cycle":
                        rows[focus][2].append(focus)
                    elif mode == "extra-module":
                        rows["Detached"] = ["local", sha(b"detached"), []]
                    elif mode == "wrong-profile":
                        altered["question"] = "M75"
                    elif mode == "license":
                        next(iter(altered["providers"].values()))["license"] = "unchecked"
                    else:
                        altered["extraction"] = None if kind == "relax" else sha(b"unrelated")
                    with self.assertRaises(ValueError):
                        models.validate(altered, kind)
            changed = deepcopy(data)
            changed["modules"][focus][1] = sha(b"other source")
            with self.assertRaises(ValueError):
                models.verify(changed, self.captures[kind])
        rust = deepcopy(self.data["relax"])
        rust["modules"]["Relax"][0] = "aeneas"
        with self.assertRaises(ValueError):
            models.validate(rust, "relax")

    def test_missing_or_different_evidence(self):
        for kind, data in self.data.items():
            for mode in ("fresh", "objects", "kernel", "source", "admit", "type-only", "control", "drift"):
                with self.subTest(kind=kind, mode=mode):
                    damaged = deepcopy(self.captures[kind])
                    root = models.ROOTS[kind]
                    observed = damaged["receiver"]
                    if mode == "fresh":
                        damaged["fresh"] = sha(b"no kernel")
                    elif mode == "objects":
                        damaged["objects"] = "unresolved"
                    elif mode == "kernel":
                        observed["kernel"] = sha(b"another theorem")
                    elif mode == "source":
                        observed["sha256"] = sha(b"replacement")
                    elif mode == "admit":
                        observed["exports"][root]["axioms"].append("sorryAx")
                    elif mode == "type-only":
                        observed["proofs"][root] = []
                    elif mode == "control":
                        damaged["rejections"].popitem()
                    else:
                        next(iter(damaged["rejections"].values()))["source"] = sha(b"unrelated failure")
                    with self.assertRaises(ValueError):
                        models.verify(data, damaged)
