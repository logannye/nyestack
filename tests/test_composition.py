"""Drive contract planning and typed evidence through the public CLI in a clean Git consumer."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts/verification_gate.py"
RULES = {
    "cache": {"kind": "proof", "theorem": "Cache.bound", "toolchain": "lean-4",
              "statement_sha256": "a" * 64, "axioms": ["propext", "Classical.choice"]},
    "worker": {"kind": "budget", "unit": "MiB", "limit": 128, "phases": {"boot": ["cache", "heap"]}},
    "store": {"kind": "interval", "unit": "ms", "min": 0, "max": 40},
    "boot": {"kind": "startup", "services": ["api", "worker", "store"]},
    "api": {"kind": "performance", "metric": "p95", "unit": "ms", "workload_sha256": "b" * 64,
            "max": 80, "min_samples": 100},
    "billing": {"kind": "test"},
}
PROVIDERS = {"worker": ["cache"], "boot": ["worker", "store"], "api": ["boot"], "billing": ["store"]}
FACTS = {
    "cache": {"theorem": "Cache.bound", "toolchain": "lean-4", "statement_sha256": "a" * 64,
              "axioms": ["propext"], "report_sha256": "c" * 64},
    "worker": {"unit": "MiB", "phases": {"boot": {"cache": 32, "heap": 96}}},
    "store": {"unit": "ms", "min": 5, "max": 40},
    "boot": {"needs": {"api": ["worker"], "worker": ["store"], "store": []}},
    "api": {"metric": "p95", "unit": "ms", "workload_sha256": "b" * 64, "value": 80, "samples": 100,
            "report_sha256": "d" * 64},
}


class CompositionTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)
        self.repo = self.tmp / "consumer"
        self.repo.mkdir()
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "Test runner", "GIT_AUTHOR_EMAIL": "tests@localhost",
                    "GIT_COMMITTER_NAME": "Test runner", "GIT_COMMITTER_EMAIL": "tests@localhost"}
        self.git("init", "-q")
        self.context = self.tmp / "context.json"
        self.config = {"target": "example/app:main", "generation": 7, "config_sha256": "e" * 64}
        self.context.write_text(json.dumps(self.config))
        policy = self.repo / ".nyestack"
        policy.mkdir()
        guarantees, contracts = [], {}
        for name, rule in RULES.items():
            check = {"id": "joint", "issuer": name + "-runner"}
            guarantees.append({"id": name, "paths": ["src/" + name], "skills": ["verify-journey"],
                               "stages": {"merge": [check]}})
            stage = {"requires": {p: "joint" for p in PROVIDERS.get(name, [])},
                     "checks": {"joint": {"scope": name + " cold start", "rule": rule}}}
            contracts[name] = {"owner": name, "promise": name + " ready", "assumptions": [],
                               "stages": {"merge": stage}}
        self.manifest = {"version": 1, "guarantees": guarantees}
        (policy / "guarantees.json").write_text(json.dumps(self.manifest))
        self.registry = policy / "contracts.json"
        self.data = {"version": 1, "contracts": contracts, "coverage": {"merge": ["src/*"]}}
        (self.repo / "src").mkdir()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", self.repo, *args], env=self.env, text=True).strip()

    def combine(self, path="src/cache"):
        self.registry.write_text(json.dumps(self.data))
        self.git("add", "-A")
        self.git("commit", "-qm", "trusted contracts")
        self.base = self.git("rev-parse", "HEAD")
        (self.repo / "guide").write_text("head alone has no source changes")
        self.git("add", "guide")
        self.git("commit", "-qm", "documentation")
        self.head = self.git("rev-parse", "HEAD")
        (self.repo / path).write_text("integration change")
        self.make_candidate()

    def make_candidate(self):
        self.git("add", "-A")
        self.candidate = self.git("commit-tree", self.git("write-tree"), "-p", self.base,
                                  "-p", self.head, "-m", "combined change")

    def cli(self, action, *args, code=0):
        result = subprocess.run([sys.executable, "-B", TOOL, action, "--repo", self.repo,
                                 "--base", self.base, "--head", self.head, "--candidate", self.candidate,
                                 "--stage", "merge", "--context", self.context, *args],
                                env=self.env, cwd=self.tmp, capture_output=True, text=True, timeout=12)
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        if code == 2:
            self.assertIn("NYE-VERIFY-001", result.stderr)
            return result.stderr
        output = json.loads(result.stdout)
        if action == "verify":
            self.assertEqual(output["verdict"], {0: "pass", 1: "hold", 3: "not-applicable"}[code])
        return output

    def issue(self, name, *, status="pass", **changes):
        identity = {"plan_sha256": self.plan["plan_sha256"], "guarantee": name,
                    "check": "joint", "issuer": name + "-runner"}
        evidence = {**identity, "scope": name + " cold start", "kind": RULES[name]["kind"],
                    "facts": FACTS[name], **changes}
        raw = (json.dumps(evidence, indent=2) + "\n").encode()
        (self.tmp / name).write_bytes(raw)
        receipt = {**identity, "version": 1, "status": status, "evidence_sha256": hashlib.sha256(raw).hexdigest()}
        (self.tmp / (name + ".receipt")).write_text(json.dumps(receipt))

    def prepare(self):
        self.combine()
        self.plan = self.cli("plan")
        for name in FACTS:
            self.issue(name)

    def verify(self, code=0, omit=None):
        receipts = [arg for name in FACTS for arg in ("--receipt", name + ".receipt")]
        evidence = [arg for name in reversed(FACTS) if name != omit for arg in ("--evidence", name)]
        return self.cli("verify", *receipts, *evidence, code=code)

    def test_combined_change_invalidates_consumers_but_only_collects_other_premises(self):
        self.prepare()
        composition = self.plan["composition"]
        self.assertEqual(composition["invalidated"], ["api", "boot", "cache", "worker"])
        self.assertEqual(composition["premises"], ["store"])
        self.assertEqual(set(composition["contracts"]), set(FACTS))
        self.assertEqual({r["guarantee"]: r["changed_paths"] for r in self.plan["selected"]},
                         {"cache": ["src/cache"], "worker": [], "store": [], "boot": [], "api": []})
        self.assertEqual(self.plan["skills"], ["compose-guarantees", "verify-journey"])
        self.assertEqual(self.plan["obligations"], [
            {"guarantee": name, "check": "joint", "issuer": name + "-runner"} for name in sorted(FACTS)])
        passed = self.verify()
        self.assertEqual(passed["plan_sha256"], self.plan["plan_sha256"])
        self.assertEqual(passed["observations"]["boot/joint"], {"rank": {"store": 0, "worker": 1, "api": 2}})
        self.assertEqual(passed["observations"]["worker/joint"]["totals"], {"boot": 128})
        self.assertEqual(passed["observations"]["api/joint"]["value"], 80)

    def test_nested_checkout_cannot_skip_providers_or_typed_observations(self):
        self.prepare()
        self.repo = self.repo / "src"
        self.assertEqual(self.cli("plan"), self.plan)
        self.assertIn("missing evidence", str(self.verify(code=1, omit="store")))
        self.verify()

    def test_explicit_assignment_also_requires_the_full_chain(self):
        self.combine("README")
        self.cli("verify", code=3)
        plan = self.cli("plan", "--require-guarantee", "cache")
        self.assertEqual({r["guarantee"] for r in plan["obligations"]}, set(FACTS))
        self.assertEqual([r["guarantee"] for r in plan["selected"] if r["assigned"]], ["cache"])

    def test_passing_receipts_cannot_hide_joint_violation(self):
        self.prepare()
        for name, changes, reason in (
            ("boot", {"needs": {"api": ["worker"], "worker": ["store"], "store": ["api"]}}, "cycle"),
            ("worker", {"phases": {"boot": {"cache": 33, "heap": 96}}}, "129 MiB"),
            ("store", {"max": 41}, "outside consumer"),
            ("cache", {"axioms": ["propext", "newAxiom"]}, "axiom"),
            ("cache", {"theorem": "Cache.other"}, "theorem"),
            ("cache", {"toolchain": "lean-3"}, "toolchain"),
            ("cache", {"statement_sha256": "f" * 64}, "digest"),
            ("api", {"workload_sha256": "f" * 64}, "workload"),
            ("api", {"samples": 99}, "99 samples"),
            ("api", {"value": 81}, "81 ms"),
        ):
            with self.subTest(name=name, changes=changes):
                self.issue(name, facts={**FACTS[name], **changes})
                result = self.verify(code=1)
                self.assertEqual(len(result["problems"]), 1)
                self.assertIn(name + "/joint", result["problems"][0])
                self.assertIn(reason, result["problems"][0])
                self.issue(name)
        self.verify()

    def test_observation_must_match_raw_bytes_scope_kind_and_current_plan(self):
        self.prepare()
        self.assertIn("store/joint: missing evidence", self.verify(code=1, omit="store")["problems"][0])
        path = self.tmp / "store"
        path.write_bytes(path.read_bytes() + b" ")
        self.assertIn("store/joint", self.verify(code=2))
        for change in ({"kind": "test"}, {"scope": "warm start"}, {"plan_sha256": "f" * 64}):
            with self.subTest(change=change):
                self.issue("store", **change)
                self.assertIn("store/joint", self.verify(code=2))
        self.issue("store", status="unknown")
        self.assertIn("store/joint: unknown", self.verify(code=1)["problems"][0])
        self.issue("store")
        self.verify()
        self.context.write_text(json.dumps({**self.config, "generation": 8}))
        self.assertIn("stale", self.verify(code=1)["problems"][0])

    def test_policy_cycle_is_unresolved_even_before_observation(self):
        self.data["contracts"]["cache"]["stages"]["merge"]["requires"] = {"worker": "joint"}
        self.combine()
        self.assertIn("unsupported circular evidence", self.cli("plan", code=2))

    def test_unclassified_source_change_fails_closed(self):
        self.combine("src/new-writer")
        error = self.cli("plan", code=2)
        self.assertIn("NYE-CONTRACT-001", error)
        self.assertIn("src/new-writer", error)

    def test_authorized_successor_cannot_lower_current_evidence_bar(self):
        self.combine()
        self.data["contracts"]["api"]["stages"]["merge"]["requires"] = {}
        self.registry.write_text(json.dumps(self.data))
        self.make_candidate()
        self.assertIn("successor", self.cli("plan", code=2))
        successor = json.dumps([self.manifest, self.data], sort_keys=True, separators=(",", ":")).encode()
        digest = hashlib.sha256(successor).hexdigest()
        self.context.write_text(json.dumps({**self.config, "successor_sha256": "f" * 64}))
        self.assertIn("successor", self.cli("plan", code=2))
        self.context.write_text(json.dumps({**self.config, "successor_sha256": digest}))
        current = self.cli("plan")["composition"]
        self.assertEqual(current["invalidated"], sorted(RULES))
        self.assertEqual(current["contracts"]["api"]["stages"]["merge"]["requires"], {"boot": "joint"})
