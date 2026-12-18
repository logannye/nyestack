"""Exercise the project-side discovery protocol using synthetic files in an isolated directory."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts/research.py"


def expected_id(value):
    wire = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(wire.encode("utf-8")).hexdigest()


class Registration(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        # The CLI must never try opening paths from data. They deliberately do not exist here.
        self.source = {"path": str(self.root / "Example.lean"), "sha256": "e" * 64}
        self.receipt = {"path": str(self.root / "sample.atlas-lean.jsonl"), "sha256": "f" * 64}
        self.context = [
            "Finite sample",
            "Interval bound",
            "a ≤ b",
            "Finite intervals",
            ["nonempty"],
            "Pinned checker",
            "No additional axioms",
        ]
        self.entry = dict(
            zip(("project", "name", "claim", "scope", "assumptions", "toolchain", "axioms"), self.context)
        )
        self.entry.update(
            version=1, sources=[self.source], receipts=[self.receipt], status="locally-checked"
        )
        self.use = dict(
            provider="Provider/theorem",
            revision="0" * 64,
            receipt="f" * 64,
            adapter="identity",
            check="same inputs",
        )
        self.plan = dict(
            evidence="verification outcome",
            terms=["counting", "toolchain"],
            needs=[
                dict(
                    key="bounds",
                    kind="bridge",
                    statement="Check interval endpoints.",
                    check="Compare domains.",
                )
            ],
            routes=[
                dict(key="first", needs=["bounds"], uses=[], note="Requires an adapter."),
                dict(key="second", needs=[], uses=[self.use], note="Recorded use."),
            ],
            captures=[dict(name="sample", module="Example", source="e" * 64, receipt="f" * 64)],
        )
        self.package = dict(
            self.plan, schema="nyestack.discovery/1", statement_version=expected_id(self.context)
        )
        self.put("entry.json", self.entry)
        self.put("plan.json", self.plan)
        self.put("sample.atlas.json", self.package)

    def put(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding="utf-8")

    def run_cli(self, *args, rejected=""):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        p = subprocess.run(
            [sys.executable, "-IB", str(TOOL), *args],
            cwd=self.root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(before, {f.name: f.read_bytes() for f in self.root.iterdir()})
        if rejected:
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse(p.stdout)
            self.assertIn("NYE-RESEARCH-01", p.stderr.decode())
            self.assertIn(rejected, p.stderr.decode())
            self.assertNotIn("Traceback", p.stderr.decode())
            return
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        return json.loads(p.stdout)

    def example(self):
        packet = self.root / "sample.atlas.json"
        attached = {
            **self.entry,
            "sources": [
                self.source,
                dict(path=str(packet), sha256=sha256(packet.read_bytes()).hexdigest()),
            ],
        }
        common = dict(
            schema="nyestack.discovery/1", grants_reuse=False, snapshot="1" * 64, generation="2" * 64
        )
        self.report = dict(
            common, action="check", database_sha256="3" * 64, integrity=dict(node=71, subject=71, search=71)
        )
        self.show = dict(
            common,
            action="show",
            projection=deepcopy(self.package),
            revision=expected_id(attached),
            status="locally-checked",
            active=True,
            requires_recheck=False,
            name=self.entry["name"],
            kind="Contribution",
            file_check="direct citations match",
            sources=[dict(row, role="source", pin="match") for row in attached["sources"]]
            + [dict(self.receipt, role="receipt", pin="match")],
        )
        self.put("readback.json", self.show)
        self.put("check.json", self.report)
        self.put("ready.json", attached)
        return attached

    def verify(self, rejected=""):
        return self.run_cli(
            "verify", "ready.json", "sample.atlas.json", "readback.json", "check.json", rejected=rejected
        )

    def test_packet_round_trip(self):
        self.assertEqual(self.run_cli("packet", "entry.json", "plan.json"), self.package)
        ready = self.example()
        self.assertEqual(self.run_cli("attach", "entry.json", "sample.atlas.json"), ready)
        self.show["projection"]["routes"].reverse()
        self.show["projection"]["terms"].reverse()
        self.show["sources"].reverse()
        self.put("readback.json", self.show)
        outcome = self.verify()
        self.assertEqual(outcome["entry"], expected_id(ready))
        self.assertFalse(outcome["grants_reuse"])

    def test_drop_or_change_material_data(self):
        self.example()
        for label, mutate in [
            ("generation", lambda d: d.update(generation="9" * 64)),
            ("snapshot", lambda d: d.update(snapshot="9" * 64)),
            ("reuse flag", lambda d: d.update(grants_reuse=True)),
            ("projection", lambda d: d["projection"].update(override=True)),
            ("entry mismatch", lambda d: d.update(revision="8" * 64)),
            ("entry mismatch", lambda d: d.update(requires_recheck=True)),
            ("entry mismatch", lambda d: d.update(active=False)),
            ("citations", lambda d: d["sources"].pop()),
            ("citations", lambda d: d["sources"][0].update(pin="changed")),
            ("projection", lambda d: d["projection"]["routes"].pop()),
            ("projection", lambda d: d["projection"]["needs"].clear()),
            ("projection", lambda d: d["projection"]["captures"][0].update(module="Other")),
            ("projection", lambda d: d["projection"]["routes"][1]["uses"][0].update(revision="3" * 64)),
            ("reuse flag", lambda d: d.update(grants_reuse=True)),
        ]:
            with self.subTest(case=label):
                changed = deepcopy(self.show)
                mutate(changed)
                self.put("readback.json", changed)
                self.verify(label)
        self.put("readback.json", self.show)
        self.report["integrity"]["node"] += 1
        self.put("check.json", self.report)
        self.verify("check.integrity")

    def test_boolean_is_not_a_count(self):
        self.example()
        for key in ("node", "subject", "search"):
            with self.subTest(field=key):
                counts = dict(node=1, subject=1, search=1)
                counts[key] = True
                self.put("check.json", dict(self.report, integrity=counts))
                self.verify("check.integrity")

    def test_invalid_plan(self):
        for label, mutate in [
            ("terms", lambda d: d["terms"].append("counting")),
            ("statement", lambda d: d["needs"][0].update(statement="")),
            ("check", lambda d: d["needs"][0].update(check=42)),
            ("note", lambda d: d["routes"][0].update(note="two\nlines")),
            ("adapter", lambda d: d["routes"][1]["uses"][0].update(adapter=" ")),
            ("evidence", lambda d: d.update(command="untrusted")),
            ("routes", lambda d: d["routes"][1]["uses"][0].update(receipt="0" * 64)),
            ("needs", lambda d: d["routes"].pop(0)),
            ("captures", lambda d: d["captures"][0].update(source="1" * 64)),
            ("repeated use", lambda d: d["routes"][1]["uses"].append(self.use)),
        ]:
            with self.subTest(case=label):
                changed = deepcopy(self.plan)
                mutate(changed)
                self.put("plan.json", changed)
                self.run_cli("packet", "entry.json", "plan.json", rejected=label)
        (self.root / "plan.json").write_bytes(b'{"terms":[],"terms":[]}')
        self.run_cli("packet", "entry.json", "plan.json", rejected="duplicate key")

    def test_changed_subject_and_packet(self):
        self.example()
        self.entry["assumptions"] = []
        self.put("entry.json", self.entry)
        self.run_cli("attach", "entry.json", "sample.atlas.json", rejected="statement")
        self.run_cli("attach", "ready.json", "sample.atlas.json", rejected="already attached")
        packet = self.root / "sample.atlas.json"
        packet.write_bytes(packet.read_bytes() + b"\n")
        self.verify("packet pin mismatch")


if __name__ == "__main__":
    unittest.main()
