"""Challenge the independent denominator, protected target and observation boundary."""

from copy import deepcopy
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FORMAL = run_path(str(ROOT / "skills/engineering-mode/scripts/formal.py"))
TARGETS = FORMAL["disk_registry"]()[0]
RESERVE = "skills/verify-contracts/references/lean/Reserve.lean"


INDEX = FORMAL["TARGETS"]
EXTRA = FORMAL["PART_PREFIX"] + "trial.json"
TRANSITION = run_path(str(ROOT / "skills/engineering-mode/scripts/successor.py"))


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def combine(root, parts):
    pins = {name: FORMAL["digest"](raw) for name, raw in parts.items()}
    return {INDEX: wire(dict(root, version=2, parts=pins)), **parts}


class PartitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = dict(TARGETS, modules={})
        cls.row = TARGETS["modules"][RESERVE]
        cls.legacy = {INDEX: wire(dict(cls.root, modules={RESERVE: cls.row}))}
        cls.part = wire(dict(version=1, modules={RESERVE: cls.row}))
        cls.split = combine(cls.root, {EXTRA: cls.part})

    def test_both_encodings_and_independent_file_pins(self):
        read = FORMAL["tree_registry"]
        old, first = read(self.legacy)
        current, pins = read(self.split)
        self.assertEqual(old, current)
        self.assertNotEqual(first[INDEX], pins[INDEX])
        self.assertEqual(set(pins), set(self.split))
        self.assertEqual(pins[EXTRA], FORMAL["digest"](self.part))
        with self.assertRaisesRegex(ValueError, "protected parent"):
            FORMAL["select_registry"](ROOT, self.split, None)

    def test_portable_reader_checks_regular_files_and_exact_bytes(self):
        with TemporaryDirectory() as directory:
            ref = Path(directory)
            read = FORMAL["disk_registry"]
            for path, raw in self.split.items():
                (ref / Path(path).name).write_bytes(raw)
            self.assertEqual(read(ref), FORMAL["tree_registry"](self.split))
            file = ref / Path(EXTRA).name
            file.write_bytes(self.part + b" ")
            with self.assertRaisesRegex(ValueError, "exact reviewed part"):
                read(ref)
            other = file.rename(ref / "elsewhere")
            other.write_bytes(self.part)
            file.symlink_to(other)
            with self.assertRaisesRegex(ValueError, "regular registry"):
                read(ref)
            file.unlink()
            with self.assertRaisesRegex(ValueError, "missing"):
                read(ref)

    def test_missing_ambiguous_undeclared_and_unbounded_inputs(self):
        read = FORMAL["tree_registry"]
        large = self.part.ljust(1 + FORMAL["GATE"]["LIMIT"], b" ")
        second = EXTRA.replace("trial", "another")
        cases = [
            ({}, "restore the reviewed"),
            ({INDEX: self.split[INDEX]}, "missing"),
            ({**self.split, second: self.part}, "unlisted"),
            ({**self.legacy, EXTRA: self.part}, "unlisted"),
            ({INDEX: self.split[INDEX], EXTRA: b"malformed"}, "exact reviewed part"),
            (combine(self.root, {EXTRA: self.part, second: self.part}), "one owner"),
            (combine(json.loads(self.legacy[INDEX]), {EXTRA: self.part}), "one owner"),
            (combine(self.root, {EXTRA: large}), "at most 1 MiB"),
            (combine(self.root, {}), "between one"),
            (combine(self.root, {EXTRA.replace("trial", f"a{i}"): self.part for i in range(17)}), "between one"),
            (combine(self.root, {EXTRA: b'{"version":1,"version":1,"modules":{}}'}), "duplicate JSON"),
            (combine(self.root, {EXTRA: wire(dict(version=1, modules={}))}), "nonempty"),
            (combine(self.root, {EXTRA: wire(dict(version=True, modules={"a": 1}))}), "version 1"),
            (combine(self.root, {EXTRA: wire(dict(version=1, modules={"a": 1}, runs={}))}), "exactly"),
            ({INDEX: wire(dict(self.root, version=2, parts={EXTRA: 0}))}, "SHA-256"),
            ({INDEX: wire(dict(self.root, parts={}))}, "exactly"),
        ]
        for version in (True, 2.0, None, 0, 3):
            cases.append(({INDEX: wire(dict(self.root, version=version))}, "schema"))
        for path in ("../a.json", EXTRA.replace("trial", "../sibling"), EXTRA.upper(), EXTRA + ".txt"):
            cases.append((combine(self.root, {path: self.part}), "lowercase"))
        for i, (files, why) in enumerate(cases):
            with self.subTest(i=i), self.assertRaisesRegex(ValueError, why):
                read(files)

    def test_successor_retains_rules_in_every_part(self):
        controls = {n: (ROOT / n).read_bytes() for n in (
            TRANSITION["GATE"]["POLICY"], TRANSITION["CONTRACT"], TRANSITION["CAPS"]["CONTRACTS"])}
        old = {**controls, **self.legacy}
        split = {**controls, **self.split}
        keep = TRANSITION["obligations"]
        self.assertTrue(keep(old, split))
        with self.assertRaisesRegex(ValueError, "after migration"):
            keep(split, old)
        for field in ("lean", "observer", "tlc"):
            changed = combine(dict(self.root, **{field: "0" * 64}), {EXTRA: self.part})
            with self.assertRaisesRegex(ValueError, field):
                keep(split, {**controls, **changed})
        for field in ("axioms", "shape", "deleted", "imports", "run"):
            data = json.loads(self.part)
            rule = data["modules"][RESERVE]
            root = deepcopy(self.root)
            if field == "run":
                root["runs"].pop(next(iter(root["runs"])))
            elif field == "deleted":
                data["modules"] = {"replacement.lean": rule}
            elif field == "imports":
                rule["imports"]["unreviewed"] = {}
            else:
                rule["exports"]["reserve_exact"][field] = ["Unreviewed.x"] if field == "axioms" else "0" * 64
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "existing target"):
                keep(split, {**controls, **combine(root, {EXTRA: wire(data)})})

    def test_repartition_requires_exact_prior_approval(self):
        paths = (TRANSITION["TICKET"], TRANSITION["CONTRACT"], TRANSITION["GATE"]["POLICY"],
                 TRANSITION["CAPS"]["CONTRACTS"])
        base = {**{p: (ROOT / p).read_bytes() for p in paths}, **self.legacy}
        caps = TRANSITION["CAPS"]["CONTRACTS"]
        roles = json.loads(base[caps])
        roles["resources"][EXTRA] = "policy"
        next_files = {**base, **self.split, caps: wire(roles)}
        ticket = TRANSITION["TICKET"]
        approval = TRANSITION["proposal"](base, next_files, "Move a target into a checked part")
        self.assertIn(EXTRA, approval["paths"])
        approved = {**base, ticket: wire(approval)}
        reviewed = {**next_files, ticket: approved[ticket]}
        authorize = TRANSITION["authorize"]
        self.assertEqual(authorize(base, approved), {})
        self.assertTrue(authorize(approved, reviewed))
        with self.assertRaisesRegex(ValueError, "alone"):
            authorize(base, reviewed)
        altered = {**reviewed, **combine(self.root, {EXTRA: self.part + b"\n"})}
        self.assertEqual(FORMAL["tree_registry"](altered)[0], FORMAL["tree_registry"](reviewed)[0])
        with self.assertRaisesRegex(ValueError, "unapproved"):
            authorize(approved, altered)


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

    def test_complete_physical_partition_preserves_every_planned_observation(self):
        root = json.loads((ROOT / INDEX).read_bytes())
        parts = {p: (ROOT / p).read_bytes() for p in root.pop("parts", {})}
        row = root["modules"].pop(RESERVE)
        parts[EXTRA] = wire(dict(version=1, modules={RESERVE: row}))
        candidate = combine(root, parts)
        logical, pins = FORMAL["tree_registry"](candidate)
        self.assertEqual(set(pins), set(candidate))
        self.assertEqual(logical, TARGETS)
        plan = FORMAL["plan"]
        self.assertEqual(plan(self.blobs, TARGETS, "tree", "run"), plan(self.blobs, logical, "tree", "run"))

    def test_real_registry_needs_the_reviewed_base_and_protected_role(self):
        caps = TRANSITION["CAPS"]
        ticket = TRANSITION["TICKET"]
        old = caps["checkout"](ROOT)
        for path in (ticket, TRANSITION["GATE"]["POLICY"], TRANSITION["CONTRACT"]):
            old[path] = (ROOT / path).read_bytes()
        root = json.loads(old[INDEX])
        parts = {p: old[p] for p in root.pop("parts", {})}
        parts[EXTRA] = wire(dict(version=1, modules={RESERVE: root["modules"].pop(RESERVE)}))
        candidate = {**old, **combine(root, parts)}
        roles = json.loads(old[caps["CONTRACTS"]])
        roles["resources"][EXTRA] = "input"
        candidate[caps["CONTRACTS"]] = wire(roles)
        with self.assertRaisesRegex(ValueError, "as policy"):
            caps["validate"](candidate)
        roles["resources"][EXTRA] = "policy"
        candidate[caps["CONTRACTS"]] = wire(roles)
        candidate.update(caps["generate"](candidate))
        caps["reconcile"](candidate)
        intent = wire(TRANSITION["proposal"](old, candidate, "Bind a partition of the live registry"))
        approved = {**old, ticket: intent}
        choose = FORMAL["select_registry"]
        with patch.dict(FORMAL["INV"], read_tree=lambda repo, parent: (parent, old)):
            with self.assertRaisesRegex(ValueError, "unapproved"):
                choose(ROOT, candidate, "before-approval")
        candidate[ticket] = intent
        with patch.dict(FORMAL["INV"], read_tree=lambda repo, parent: (parent, approved)):
            self.assertEqual(choose(ROOT, candidate, "approved"), TARGETS)
        drift = {**approved, INDEX: old[INDEX] + b" "}
        with patch.dict(FORMAL["INV"], read_tree=lambda repo, parent: (parent, drift)):
            with self.assertRaisesRegex(ValueError, "entire protected base"):
                choose(ROOT, candidate, "wrong-controller")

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
        self.assertIn('skills/engineering-mode/references/formal-part-*.json', workflow)
        self.assertNotIn('--base "$TRUSTED_PARENT"', workflow)
        self.assertNotIn("pull_request_target", workflow)
        self.assertNotIn("write", workflow)


class CompilerTransitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {str(p.relative_to(ROOT)): p.read_bytes() for directory in ("skills", "examples")
                     for p in (ROOT / directory).rglob("*") if p.name.endswith(FORMAL["FORMAL"])}
        for path in (*FORMAL["disk_registry"]()[1], TRANSITION["CAPS"]["CONTRACTS"], TRANSITION["TICKET"], TRANSITION["CONTRACT"],
                     TRANSITION["GATE"]["POLICY"]):
            cls.files[path] = (ROOT / path).read_bytes()

    def test_parent_and_controller_derived_program(self):
        files = self.files
        self.assertEqual(FORMAL["identity"](TARGETS), FORMAL["PARENT_REGISTRY"])
        self.assertEqual(FORMAL["lean_sources"](files), FORMAL["PARENT_SOURCES"])
        observer = files[FORMAL["OBSERVER"]]
        program = FORMAL["inspection_program"]
        self.assertEqual(program(observer, FORMAL["LEAN"]), observer)
        self.assertEqual(FORMAL["digest"](program(observer, FORMAL["PORT"])), FORMAL["PORT_OBSERVER"])
        for source, commit in ((observer + b" ", FORMAL["PORT"]), (observer, "0" * 40)):
            with self.assertRaisesRegex(ValueError, "NYE-TARGET-01"):
                program(source, commit)

    def test_version_labels_cannot_switch_the_registry(self):
        files = self.files
        trial = dict(TARGETS, lean=FORMAL["PORT"])
        with self.assertRaisesRegex(ValueError, "complete reviewed"):
            FORMAL["inventory"](files, trial)
        for left, right in ((TARGETS, trial), (trial, TARGETS), (TARGETS, dict(trial, lean="0" * 40))):
            with self.assertRaisesRegex(ValueError, "NYE-POLICY-01"):
                TRANSITION["lean_port"](files, files, left, right)
        with self.assertRaisesRegex(ValueError, "protected parent"):
            FORMAL["select_registry"](ROOT, {INDEX: wire(dict(trial, modules={RESERVE: trial["modules"][RESERVE]}))},
                                      None)

    def test_freeze_includes_sources_and_local_toolchain(self):
        files = self.files
        tampered = {**files, RESERVE: files[RESERVE] + b" "}
        self.assertNotEqual(FORMAL["lean_sources"](tampered), FORMAL["PARENT_SOURCES"])
        with self.assertRaisesRegex(ValueError, "parent registry"):
            TRANSITION["lean_port"](tampered, files, TARGETS, dict(TARGETS, lean=FORMAL["PORT"]))
        with self.assertRaisesRegex(ValueError, "NYE-POLICY-01"):
            TRANSITION["authorize"](files, {**files, "lean-toolchain": b"nightly\n"})


if __name__ == "__main__":
    unittest.main()
