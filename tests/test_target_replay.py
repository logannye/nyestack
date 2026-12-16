"""Challenge the independent denominator, protected target and observation boundary."""

from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FORMAL = run_path(str(ROOT / "skills/engineering-mode/scripts/formal.py"))
TARGETS = json.loads((ROOT / FORMAL["TARGETS"]).read_bytes())
RESERVE = "skills/verify-contracts/references/lean/Reserve.lean"


class TargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blobs = {str(p.relative_to(ROOT)): p.read_bytes() for directory in ("skills", "examples")
                     for p in (ROOT / directory).rglob("*") if p.name.endswith(FORMAL["FORMAL"])}

    def test_missing_added_moved_and_weakened_inputs_are_not_authoritative(self):
        plan = FORMAL["plan"](self.blobs, TARGETS, "tree", "run")
        self.assertIn(RESERVE, plan["obligations"])
        for change in ("extra", "delete", "move", "control"):
            blobs = self.blobs.copy()
            name = RESERVE
            if change in ("delete", "move"):
                del blobs[RESERVE]
            if change in ("move", "extra"):
                name = RESERVE.replace("Reserve", "Neighbor")
                blobs[name] = b"theorem witness : False := by decide\n"
            if change == "control":
                name = next(p for p in blobs if p.endswith("Unfenced.cfg"))
                blobs[name] = blobs[name].replace(b"FALSE", b"TRUE")
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, name):
                FORMAL["inventory"](blobs, TARGETS)

    def test_every_attempt_needs_one_controller_observation_per_target(self):
        plan = FORMAL["plan"](self.blobs, TARGETS, "abc", "run.1")
        good = [{"plan": FORMAL["identity"](plan), "target": name, "kind": spec["kind"],
                 "result": spec["expected"], "detail": {}} for name, spec in plan["obligations"].items()]
        result = FORMAL["reconcile"](plan, list(reversed(good)))
        self.assertEqual(result["count"], len(good))
        for bad in (good[:-1], good + good[:1], [dict(good[0], kind="control"), *good[1:]],
                    [dict(good[0], target="self-issued"), *good[1:]], [dict(good[-1], result="unavailable"), *good[:-1]]):
            with self.assertRaises(ValueError):
                FORMAL["reconcile"](plan, bad)
        for field in ("tree", "run", "trust", "checker"):
            with self.assertRaisesRegex(ValueError, "tree, checker"):
                FORMAL["reconcile"]({**plan, field: "other"}, good)

    def test_shape_axioms_and_all_named_exports_are_checked(self):
        target = TARGETS["modules"][RESERVE]["exports"]
        for key in ("reserve", "reserve_exact"):
            for change in ("delete", "axioms", "shape"):
                actual = deepcopy(target)
                if change == "delete":
                    del actual[key]
                elif change == "shape":
                    actual[key]["shape"] = "0" * 64
                else:
                    actual[key]["axioms"].append("Unreviewed.premise")
                with self.assertRaisesRegex(ValueError, key):
                    FORMAL["compare"](RESERVE, target, actual)
        extra = {**target, "another": target["reserve_exact"]}
        with self.assertRaisesRegex(ValueError, "another"):
            FORMAL["compare"](RESERVE, target, extra)

    def test_imports_are_acyclic_reachable_and_pinned(self):
        order = FORMAL["import_order"]
        helpers = {"Base": b"import Std\n", "Mid": b"import Base\n"}
        self.assertEqual(order(b"import Mid", helpers, "demo"), ["Base", "Mid"])
        for candidate in ({}, {**helpers, "Base": b"import Mid"}, {**helpers, "Extra": b"import Std"}):
            with self.assertRaises(ValueError):
                order(b"import Mid", candidate, "demo")
        registry = deepcopy(TARGETS)
        helper = "skills/demo/Helper.lean"
        data = b"theorem unit : True := by decide\n"
        registry["modules"][RESERVE]["imports"]["Helper"] = {"path": helper, "sha256": FORMAL["digest"](data)}
        self.assertIn(helper, FORMAL["inventory"]({**self.blobs, helper: data}, registry))
        with self.assertRaisesRegex(ValueError, "Helper"):
            FORMAL["inventory"]({**self.blobs, helper: data + b"-- changed"}, registry)

    def test_workflow_keeps_authority_separate_from_checkout(self):
        workflow = (ROOT / ".github/workflows/target-replay.yml").read_text()
        for fragment in ('git archive "$authority" skills', 'authority="$BASE_SHA"', 'git rev-parse HEAD^2',
                         "persist-credentials: false", "contents: read", "--isolated --report",
                         '$GITHUB_RUN_ID/$GITHUB_RUN_ATTEMPT', 'python3 -IB "$CONTROLLER/'):
            self.assertIn(fragment, workflow)
        self.assertIn('TRUSTED_PARENT=$authority', workflow)
        self.assertNotIn('--base "$TRUSTED_PARENT"', workflow)
        self.assertNotIn("pull_request_target", workflow)
        self.assertNotIn("write", workflow)


if __name__ == "__main__":
    unittest.main()
