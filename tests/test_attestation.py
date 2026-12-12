"""End-to-end signed verification on two-parent Git candidates. Only ephemeral test keys."""

import base64
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts/verification_gate.py"
DIGEST = "a" * 64
REPORT = b"isolated observer output"
PROOF = {"kind": "proof", "theorem": "Limit.fits", "statement_sha256": DIGEST,
         "toolchain": "lean-4", "axioms": ["propext"]}
LINK = {"kind": "implementation", "proof": "theorem", "method": "bounded", "entry": "admit",
        "target": "linux-x64", "build_sha256": "b" * 64}
BUILD = {"kind": "provenance", "builder": "isolated", "recipe_sha256": "c" * 64,
         "lock_sha256": "d" * 64, "inventory_sha256": "e" * 64}


class AttestationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.repo = self.root / "project"
        self.policy = self.repo / ".nyestack"
        self.policy.mkdir(parents=True)
        self.env = {"HOME": folder.name, "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1",
                    "LC_ALL": "C", "GIT_CONFIG_GLOBAL": os.devnull}
        self.git("init", "-q")
        self.signers = {}
        for issuer in ("proof-team", "package-team"):
            self.command("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", issuer)
            key = (self.root / (issuer + ".pub")).read_text().split()[1]
            self.signers[issuer] = {"key": key, "workflow": "checks"}
        self.context = {"target": "synthetic:main", "generation": 1, "config_sha256": DIGEST,
                        "runs": {i: {"id": "job-42", "attempt": 1} for i in self.signers}}
        self.stage = "merge"

    def command(self, *args, data=None):
        return subprocess.run(args, cwd=self.root, input=data, capture_output=True, env=self.env,
                              check=True, timeout=10).stdout.decode().strip()

    def git(self, *args):
        return self.command("git", "-C", self.repo, "-c", "user.name=Fixture",
                            "-c", "user.email=fixture@example.invalid", *args)

    def candidate(self, path, value):
        (self.repo / path).write_text(value)
        self.git("add", "-A")
        tree = self.git("write-tree")
        self.head = self.git("commit-tree", tree, "-p", self.base, "-m", "head")
        self.combined = self.git("commit-tree", tree, "-p", self.base, "-p", self.head, "-m", "candidate")

    def setup_registry(self, rules, reuse=False, extra_skills=()):
        issuers = {k: ("proof-team" if k == "theorem" else "package-team") for k in rules}
        observers = {i: self.signers[i] for i in issuers.values()}
        self.context["runs"] = {k: self.context["runs"][k] for k in observers}
        checks = {k: {"rule": r, "scope": "quota"} for k, r in rules.items()}
        if reuse:
            checks["theorem"]["reuse"] = {"independent": ["manual/*", "code"], "oracle_sha256": DIGEST,
                                          "toolchain_sha256": DIGEST}
        record = {"id": "quota", "paths": ["code", "generator"], "skills": ["verify-contracts", *extra_skills] +
                  [r["skill"] for r in rules.values() if r["kind"] == "specialist"],
                  "stages": {self.stage: [{"id": k, "issuer": v} for k, v in issuers.items()]}}
        contract = {"owner": "platform", "promise": "Quota respected", "assumptions": [],
                    "stages": {self.stage: {"checks": checks, "requires": {}}}}
        manifest = {"version": 1, "guarantees": [record]}
        registry = {"version": 1, "coverage": {self.stage: ["code", "generator"]}, "observers": observers,
                    "contracts": {"quota": contract}}
        (self.policy / "guarantees.json").write_text(json.dumps(manifest))
        (self.policy / "contracts.json").write_text(json.dumps(registry))
        (self.repo / "manual").mkdir()
        self.git("add", "-A")
        self.git("commit", "-qm", "trusted registry")
        self.base = self.git("rev-parse", "HEAD")
        self.candidate("code", "combined")

    def cli(self, action, *options, code=0):
        (self.root / "context").write_text(json.dumps(self.context))
        p = subprocess.run([sys.executable, "-IB", CLI, action, "--repo", self.repo, "--base", self.base,
                            "--head", self.head, "--candidate", self.combined, "--context", "context",
                            "--stage", self.stage, *options], cwd=self.root, env=self.env, text=True,
                           capture_output=True, timeout=15)
        self.assertEqual(p.returncode, code, (p.stdout, p.stderr))
        if code == 2:
            self.assertIn("NYE-VERIFY-001", p.stderr)
            return p.stderr
        result = json.loads(p.stdout)
        if action == "verify":
            self.assertEqual(result["verdict"], "pass" if not code else "hold")
        return result

    def observe(self, plan, name, facts, signer=None, **changes):
        item = next(o for o in plan["obligations"] if o["check"] == name)
        issuer = item["issuer"]
        binding = plan["composition"]["reusable"].get("quota/" + name, plan["plan_sha256"])
        statement = {**item, "binding": binding, "run": self.context["runs"][issuer],
                     "workflow": "checks", "report_sha256": hashlib.sha256(REPORT).hexdigest(),
                     "facts": facts, "status": "pass", **changes}
        raw = json.dumps(statement, sort_keys=True, separators=(",", ":")).encode()
        signature = self.command("ssh-keygen", "-Y", "sign", "-n", "nyestack-observation-v1",
                                 "-f", signer or issuer, data=raw)
        bundle = {"statement": statement, "signature": signature + "\n", "report": base64.b64encode(REPORT).decode()}
        (self.root / name).write_text(json.dumps(bundle))
        return bundle

    def test_signed_report_must_come_from_assigned_producer_and_attempt(self):
        self.setup_registry({"theorem": PROOF})
        plan = self.cli("plan")
        facts = {**PROOF, "report_sha256": hashlib.sha256(REPORT).hexdigest()}
        del facts["kind"]
        flags = ["--attestation", "theorem"]
        self.assertIn("missing receipt", str(self.cli("verify", code=1)))
        self.assertIn("signed policy", self.cli("verify", "--receipt", "context", code=2))
        self.observe(plan, "theorem", facts, signer="package-team")
        self.assertIn("signature verification", self.cli("verify", *flags, code=2))
        self.observe(plan, "theorem", facts, status="unknown")
        self.assertIn("unknown", str(self.cli("verify", *flags, code=1)))
        self.observe(plan, "theorem", facts, run={"id": "job-42", "attempt": 2})
        self.assertIn("stale subject", self.cli("verify", *flags, code=2))
        self.observe(plan, "theorem", facts, workflow="different")
        self.assertIn("stale subject", self.cli("verify", *flags, code=2))
        bundle = self.observe(plan, "theorem", facts)
        self.assertIn("quota/theorem", self.cli("verify", *flags)["authenticated"])
        self.assertIn("one signed", self.cli("verify", *flags, *flags, code=2))
        for field in ("report", "statement"):
            changed = deepcopy(bundle)
            if field == "report":
                changed["report"] = "MTIz"
            else:
                changed["statement"]["facts"]["axioms"] = []
            (self.root / "theorem").write_text(json.dumps(changed))
            self.cli("verify", *flags, code=2)
        self.observe(plan, "theorem", facts)
        self.candidate("manual/intro", "new subject")
        self.cli("verify", *flags, code=2)

    def test_identical_proof_inputs_can_be_shared_but_decisions_are_fresh(self):
        self.setup_registry({"theorem": PROOF}, reuse=True)
        plan = self.cli("plan")
        facts = {**PROOF, "report_sha256": hashlib.sha256(REPORT).hexdigest()}
        del facts["kind"]
        self.observe(plan, "theorem", facts)
        flags = ["--attestation", "theorem"]
        self.cli("verify", *flags)
        self.candidate("manual/intro", "a harmless change")
        self.context["generation"] += 1
        result = self.cli("verify", *flags)
        self.assertNotEqual(result["plan_sha256"], plan["plan_sha256"])
        self.context["config_sha256"] = "d" * 64
        self.cli("verify", *flags, code=2)
        self.context["config_sha256"] = DIGEST
        self.context["runs"]["proof-team"]["attempt"] = 2
        self.cli("verify", *flags, code=2)
        self.context["runs"]["proof-team"]["attempt"] = 1
        for name in ("code", "generator", "undeclared"):
            self.candidate(name, "changed")
            self.assertIn("stale subject", self.cli("verify", *flags, code=2))
            (self.repo / name).unlink()
            self.candidate("code", "combined")
            self.cli("verify", *flags)

        self.candidate("code", "new baseline with batch support")
        self.base = self.head
        self.candidate("code", "combined")
        self.assertIn("stale subject", self.cli("verify", *flags, code=2))

    def test_release_requires_separate_proof_link_and_build_observations(self):
        self.stage = "release"
        self.context["artifact_sha256"] = "f" * 64
        self.setup_registry({"theorem": PROOF, "link": LINK, "build": BUILD})
        plan = self.cli("plan")
        flags = []
        for k, rule in (("theorem", PROOF), ("build", BUILD), ("link", LINK)):
            facts = {name: v for name, v in rule.items() if name != "kind"}
            facts.update(report_sha256=hashlib.sha256(REPORT).hexdigest())
            if k != "theorem":
                facts.update(artifact_sha256=self.context["artifact_sha256"], tree=plan["subject"]["tree"])
            if k == "build":
                facts.update(signature_verified=True, outstanding_advisories=[])
                build = facts
            if k == "link":
                facts.update(theorem=PROOF["theorem"], statement_sha256=PROOF["statement_sha256"])
            self.observe(plan, k, facts)
            flags.extend(("--attestation", k))
        self.cli("verify", *flags)
        self.cli("verify", *flags[:-2], code=1)
        for key, v in (("artifact_sha256", DIGEST), ("statement_sha256", "b"*64), ("method", "tested")):
            self.observe(plan, "link", {**facts, key: v})
            self.assertIn("implementation." + key, str(self.cli("verify", *flags, code=1)))
        self.observe(plan, "link", facts)
        self.observe(plan, "build", {**build, "outstanding_advisories": ["unreviewed"]})
        self.assertIn("outstanding_advisories", str(self.cli("verify", *flags, code=1)))

    def test_specialist_runs_even_when_signer_claims_success(self):
        module = run_path(str(CLI))["composition"]()["SYSTEMS"]
        policies, samples = {}, {}
        for name in module["GUIDES"]:
            rule, good, bad = module["specialist"](name)["example"]()
            policies[name] = {"kind": "specialist", "skill": name, "policy": rule}
            samples[name] = (good, bad)
        self.setup_registry(policies)
        plan = self.cli("plan")
        flags = []
        for name, (good, bad) in samples.items():
            self.assertIn(name, plan["skills"])
            self.assertIn(name + "/check.py", plan["composition"]["tools"])
            self.observe(plan, name, good)
            flags.extend(("--attestation", name))
        self.cli("verify", *flags)
        for name, (good, bad) in samples.items():
            self.observe(plan, name, bad)
        result = self.cli("verify", *flags, code=1)
        self.assertEqual({p.split(":")[0] for p in result["problems"]}, {"quota/" + k for k in policies})

    def test_joint_rule_binds_both_checkers_and_one_delivery_log(self):
        rule, good, defects = run_path(str(CLI.with_name("try_specialists.py")))["derived_example"]()
        guides = ("reconcile-data", "verify-incremental-computation")
        self.setup_registry({"publication": rule}, extra_skills=guides)
        plan = self.cli("plan")
        for name in guides:
            self.assertIn(name, plan["skills"])
            script = CLI.parents[2] / name / "scripts/check.py"
            self.assertEqual(plan["composition"]["tools"][name + "/check.py"],
                             hashlib.sha256(script.read_bytes()).hexdigest())
        self.observe(plan, "publication", good)
        self.cli("verify", "--attestation", "publication")
        for label, bad in defects.items():
            with self.subTest(defect=label):
                self.observe(plan, "publication", bad)
                result = self.cli("verify", "--attestation", "publication", code=1)
                self.assertIn("missing policy.expected" if label == "missing_source" else "facts.views[0]",
                              str(result["problems"]))

    def test_joint_rule_rejects_a_missing_specialist(self):
        rule = run_path(str(CLI.with_name("try_specialists.py")))["derived_example"]()[0]
        self.setup_registry({"publication": rule}, extra_skills=["reconcile-data"])
        self.assertIn("verify-incremental-computation", self.cli("plan", code=2))
