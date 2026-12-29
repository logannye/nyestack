"""Compact views must preserve selection, prerequisites and contract scope across real CLI calls."""

from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "skills/engineering-mode"
ROUTER = ENTRY / "scripts/route.py"


class BriefViews(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def cli(self, *args, script=ROUTER, code=0):
        proc = subprocess.run([sys.executable, "-IB", script, *args], cwd=self.home,
                              capture_output=True, text=True, timeout=45)
        self.assertEqual(proc.returncode, code, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        if code == 2:
            self.assertFalse(proc.stdout)
            return proc.stderr
        return proc.stdout

    def compare(self, *args):
        full = json.loads(self.cli("plan", "--json", *args))
        raw = self.cli("plan", "--brief", *args)
        self.assertEqual(len(raw.splitlines()), 1)
        brief = json.loads(raw)
        self.assertEqual((brief["version"], brief["view"]), (1, "brief"))
        for key in ("registry_sha256", "state", "facts", "unapplied_facts", "required",
                    "ordering", "questions", "gate_args"):
            self.assertEqual(brief[key], full[key], key)
        self.assertEqual(brief["inspect"], [
            {key: row[key] for key in ("skill", "when", "exclude")} for row in full["inspect"]])
        self.assertEqual(set(brief.get("issues", {})),
                         {r["skill"] for r in full["decisions"] if not r["capability"]["ready_for_review"]})
        self.assertNotIn("decisions", brief)
        return brief

    def test_all_required_guides_reach_the_consumer_even_at_zero_suggestions(self):
        policy = self.home / "policy.json"
        policy.write_text(json.dumps({"version": 1, "rules": [
            {"skill": "design-interface", "paths": ["src/*"], "check": "handoff"}]}))
        task = self.home / "task"
        task.write_text("Use test-contract.")
        args = ("--policy", policy, "--task", task, "--path", "src/private-test.py")
        brief = self.compare(*args, "--fact", "mixed-versions", "--fact", "measured-comparison",
                             "--fact", "combined-acceptance", "--limit", "0")
        self.assertEqual(set(brief["required"]), {"design-interface", "assess-impact", "test-contract",
                                                 "measure-performance", "gate-integration"})
        self.assertLess(brief["required"].index("measure-performance"), brief["required"].index("gate-integration"))
        self.assertNotIn("private-test.py", json.dumps(brief))
        self.assertFalse(brief["inspect"])
        packet = self.cli(*args[:2], "brief", *args[2:], *brief["gate_args"],
                          script=ROUTER.with_name("skill_gate.py"))
        for name in brief["required"]:
            self.assertIn((ENTRY.parent / name / "SKILL.md").read_text(), packet)

    def test_ordinary_uncertain_and_extension_routes(self):
        signal = self.home / "record"
        signal.write_text("Use design-retries. We sent a payment that timed out.")
        ordinary = self.compare("--signal", signal, "--query", "Fix spelling in the heading")
        self.assertEqual((ordinary["state"], ordinary["required"], ordinary["inspect"]), ("ordinary", [], []))
        unclear = self.compare("--require", "test-contract", "--fact", "mixed-versions")
        self.assertEqual((unclear["state"], unclear["required"], unclear["unapplied_facts"]),
                         ("clarify", ["test-contract"], ["mixed-versions"]))
        extension = self.compare("--fact", "finite-cutoff")
        self.assertEqual(extension["extensions"]["analyze-minimal-counterexamples"]["finite-cutoff"],
                         "analyze-minimal-counterexamples/references/cutoffs.md")

    def test_discovery_preserves_lead_order_without_pasting_the_request(self):
        task = self.home / "task"
        task.write_text("Prove type preservation under beta reduction. PrivateMarker456.")
        args = ("--proofs", "--task", task)
        brief = self.compare(*args)
        self.assertTrue(brief["inspect"])
        leads = brief["proofs"]
        self.assertEqual(leads["status"], "open")
        self.assertIn("typed-substitution", leads["law_order"])
        full = json.loads(self.cli("plan", "--json", *args))["proofs"]
        for key in ("scope", "provider", "question_count", "question_order", "law_count", "law_order",
                    "client_count", "client_order", "via_guides"):
            self.assertEqual(leads[key], full[key])
        for key in ("request", "clients", "laws", "questions"):
            self.assertNotIn(key, leads)
        self.assertNotIn("PrivateMarker456", json.dumps(brief))

    def test_observation_counts_follow_withdrawal_without_disclosing_or_using_evidence(self):
        example = ROOT / "examples/verification/knowledge"
        policy = example / "policy.json"
        store = self.home / "ledger"

        def ledger(command, *args):
            return json.loads(self.cli(command, "--store", store, *args, script=ROUTER.with_name("knowledge.py")))

        start = ledger("init", "--policy", policy, "--expect-policy", sha256(policy.read_bytes()).hexdigest())
        item = ledger("admit", "--expect", start["token"], "--goal", "strict", "--route", "direct",
                      "--task", "source", "--run", "first", "--file", "witness=" + str(example / "witness.json"))
        args = ("--query", "Check the reservation decision", "--store", store, "--goal", "strict")
        self.assertIn("policy changed", self.cli("plan", "--brief", *args, "--expect-policy", "a" * 64, code=2))
        args += ("--expect-policy", start["policy"])
        view = self.compare(*args)
        self.assertEqual(view["observations"], {"strict": {"exact": 1, "open": 0}})
        self.assertNotIn(item["evidence"], json.dumps(view))
        self.assertEqual(view["evidence_tip"], item["token"])
        closed = ledger("withdraw", "--expect", item["token"], "--selector", "evidence:" + item["evidence"],
                        "--reason", "new review")
        reopened = self.compare(*args)
        self.assertEqual(reopened["observations"], {"strict": {"exact": 1, "open": 1}})
        self.assertEqual(reopened["evidence_tip"], closed["token"])
        self.assertEqual(ledger("status")["decisions"], 0)

    def test_partial_install_reports_issues_without_clearing_mandates(self):
        root = self.home / "partial"
        router = root / ENTRY.name
        shutil.copytree(ROUTER.parent, router / "scripts")
        (router / "references").mkdir()
        for name in ("capability-index.json", "decision-registry.json", "lean-environment.json"):
            shutil.copyfile(ENTRY / "references" / name, router / "references" / name)
        guide = root / "design-interface/SKILL.md"
        guide.parent.mkdir()
        guide.write_text((ENTRY.parent / "design-interface/SKILL.md").read_text() + "\nChanged.\n")
        script = router / "scripts/route.py"
        args = ("plan", "--brief", "--require", "design-interface", "--proofs")
        brief = json.loads(self.cli(*args, script=script))
        self.assertEqual(brief["required"], ["design-interface"])
        issue = brief["issues"]["design-interface"]
        self.assertTrue(issue["closure_mismatch"])
        self.assertGreater(issue["missing"]["count"], 0)
        self.assertEqual(issue["changed"], {"count": 1, "first": "design-interface/SKILL.md"})
        self.assertEqual(brief["proofs"]["status"], "unavailable")
        self.assertIn("NYE-MAP-02", brief["proofs"]["reason"])
        subset = json.loads(self.cli("catalog", "--brief", "--family", "Design the change", script=script, code=1))
        self.assertIn("measure-performance", subset["unavailable"])
        guide.write_text(guide.read_text().replace("name: design-interface", "name: retired"))
        self.assertIn("design-interface", self.cli(*args, script=script, code=2))

    def test_contract_preserves_input_and_output_boundary(self):
        name = "analyze-minimal-counterexamples"
        full = json.loads(self.cli("show", name))
        brief = json.loads(self.cli("show", name, "--brief"))
        for key in ("guide", "guide_sha256", "extensions", "companions", "evidence", "distinguish", "reopen"):
            self.assertEqual(brief[key], full[key])
        cap = brief["capability"]
        for key in ("consumer", "subject", "assumptions", "output", "authority", "consumes", "excludes",
                    "observer", "requires", "invalidate_on", "index_sha256", "closure_sha256", "actual_sha256",
                    "ready_for_review", "inspect_or_replay"):
            self.assertEqual(cap[key], full["capability"][key])
        self.assertEqual(brief["guide_sha256"], sha256((ENTRY.parent / brief["guide"]).read_bytes()).hexdigest())
        self.assertNotIn("files", cap)
        controller = json.loads(self.cli("show", "engineering-mode", "--brief"))
        self.assertEqual(controller["capability"]["output"], "engineering-mode.v1")

    def test_family_lookup_and_invalid_inputs(self):
        rows = json.loads((ENTRY / "references/decision-registry.json").read_bytes())["decisions"]
        catalog = json.loads(self.cli("catalog", "--brief"))
        self.assertEqual(sum(catalog["families"].values()), len(rows))
        self.assertEqual(catalog["unavailable"], [])
        family = "Design the change"
        view = json.loads(self.cli("catalog", "--brief", "--family", family))
        expected = {name: row["cue"] for name, row in rows.items() if row["family"] == family}
        self.assertEqual(view["cues"], expected)
        self.assertIn("design-interface", view["cues"])
        for argv in [("catalog", "--brief", "--family", "unregistered"),
                     ("catalog", "--family", family), ("plan", "--brief", "--query", "a", "--query", "b"),
                     ("plan", "--brief", "--json", "--require", "test-contract"),
                     ("plan", "--brief", "--path", "../src"), ("show", "unknown", "--brief")]:
            with self.subTest(argv=argv):
                self.cli(*argv, code=2)


if __name__ == "__main__":
    unittest.main()
