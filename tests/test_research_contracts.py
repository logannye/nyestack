"""Exercise the installed research checker as a caller with a separately held review."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
AUDIT = SKILLS / "audit-paper-claims"
SCRIPT = AUDIT / "scripts/check_research.py"


class ResearchRecords(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "snapshot"
        shutil.copytree(AUDIT / "examples", self.path)
        self.study = self.read("study.json")
        self.log = self.read("attempts.json")
        self.review = self.read("review.json")

    def read(self, name):
        return json.loads((self.path / name).read_text())

    def save(self, name, obj):
        (self.path / name).write_text(json.dumps(obj))

    def invoke(self, verb="check", code=0):
        args = [sys.executable, "-IB", str(SCRIPT), verb, "study.json"]
        if verb == "check":
            args.append("review.json")
        run = subprocess.run(args, cwd=self.path, capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        if code == 2:
            self.assertIn("rerun", run.stderr)
            return run.stderr
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "hold" if code else {
            "check": "current", "plan": "planned", "inspect": "unreviewed"
        }[verb])
        return report

    def test_opposite_sign_under_task_and_case_weights(self):
        # Two more successes on A and one fewer on B. Hand calculation independent of checker.
        result = self.invoke()["comparisons"]["tasks"]
        self.assertEqual(result, {"cases": 4, "groups": 2, "case": "1/4", "group": "-1/6",
                                  "attempts": 3, "difference": "-1/6"})
        (self.path / "review.json").unlink()
        self.assertEqual(self.invoke("inspect")["claims"]["table"]["status"], "unreviewed")
        (self.path / "attempts.json").unlink()
        self.assertEqual(self.invoke("plan")["plan_sha256"]["tasks"], self.log["plan_sha256"])

    def test_binding_and_independent_primary_effect(self):
        self.study["comparisons"]["tasks"]["weight"] = "case"
        self.save("study.json", self.study)
        self.assertIn("another plan", self.invoke(code=1)["errors"]["tasks"])
        # Simulate a fresh study with identical scores, while retaining the old review.
        self.log["plan_sha256"] = self.invoke("plan")["plan_sha256"]["tasks"]
        self.save("attempts.json", self.log)
        self.assertIn("primary effect 1/4", self.invoke(code=1)["errors"]["tasks"])
        self.review["differences"]["tasks"] = "1/4"
        self.save("review.json", self.review)
        self.assertEqual(self.invoke(code=1)["claims"]["table"]["status"], "reopen")

    def test_unchanged_effect_does_not_reuse_review(self):
        self.log["attempts"][0]["outcome"].update(a1=1, a3=0)
        self.save("attempts.json", self.log)
        result = self.invoke(code=1)
        self.assertEqual(result["comparisons"]["tasks"]["difference"], "-1/6")
        self.assertEqual({k: v["status"] for k, v in result["claims"].items()},
                         {"table": "reopen", "abstract": "blocked", "lemma": "current"})

    def test_attempts_and_exposure_require_complete_history(self):
        for reason, edit in [
            ("overlap", lambda r: r["exposure"]["seen_sources"].append("S")),
            ("incomplete", lambda r: r["exposure"].update(coverage="unknown")),
            ("expected attempt", lambda r: r["attempts"][2].update(number=1)),
            ("attempt budget", lambda r: r["attempts"].append(r["attempts"][0])),
            ("after completion", lambda r: r["attempts"][1].update(arm="original-v1")),
            ("unexpected arm", lambda r: r["attempts"][1].update(arm="surprise")),
            ("incomplete arms", lambda r: r["attempts"].pop()),
            ("unresolved outcome", lambda r: r["attempts"][1].update(outcome="diverged")),
            ("keys", lambda r: r["attempts"][2]["outcome"].pop("a1")),
            ("keys", lambda r: r["attempts"][2]["outcome"].update(extra=1)),
            ("binary score", lambda r: r["attempts"][0]["outcome"].update(a1=False)),
        ]:
            with self.subTest(reason=reason):
                record = json.loads(json.dumps(self.log))
                edit(record)
                self.save("attempts.json", record)
                result = self.invoke(code=1)
                self.assertIn(reason, result["errors"]["tasks"])
                self.assertEqual(result["claims"]["abstract"]["status"], "blocked")
                self.assertEqual(result["claims"]["lemma"]["status"], "current")

    def test_artifact_only_theory_and_missing_evidence(self):
        for data in (self.study, self.review):
            data["claims"].pop("table")
            data["claims"].pop("abstract")
        self.study["comparisons"] = {}
        self.review["differences"] = {}
        self.save("study.json", self.study)
        self.save("review.json", self.review)
        self.assertEqual(self.invoke()["comparisons"], {})
        proof = self.path / "prefix.md"
        proof.write_text("Changed hypothesis")
        self.assertEqual(self.invoke(code=1)["claims"]["lemma"]["status"], "reopen")
        proof.unlink()
        self.assertEqual(self.invoke(code=1)["claims"]["lemma"]["status"], "blocked")
        proof.symlink_to("study.json")
        self.assertIn("regular file", self.invoke(code=1)["errors"]["argument"])

    def test_withdrawal_or_stronger_wording_requires_review(self):
        abstract = self.study["claims"]["abstract"]
        abstract["text"] = "This holds for all tasks."
        self.save("study.json", self.study)
        self.assertEqual(self.invoke(code=1)["claims"]["abstract"]["status"], "reopen")
        self.study["claims"].pop("abstract")
        self.save("study.json", self.study)
        self.assertIn("abstract", self.invoke(code=1)["errors"]["/review"])

    def test_circular_or_missing_support_cannot_clear(self):
        for deps, message in [(["abstract", "tasks"], "circular"), (["unknown"], "missing IDs"),
                              (["tasks", "tasks"], "duplicate"), ([], "attach evidence")]:
            self.study["claims"]["table"]["uses"] = deps
            self.save("study.json", self.study)
            self.assertIn(message, self.invoke(code=2))
        self.study["claims"].clear()
        self.save("study.json", self.study)
        self.assertIn("empty audit", self.invoke(code=2))

    def test_parser_ambiguity_and_review_bypass(self):
        self.save("review.json", None)
        self.assertIn("reviewed object", self.invoke(code=2))
        self.save("review.json", self.review)
        path = self.path / "attempts.json"
        raw = path.read_text()
        path.write_text(raw.replace('"a1":', '"a1":1,"a1":', 1))
        self.assertIn("duplicate JSON key", self.invoke(code=1)["errors"]["tasks"])
        path.write_text(json.dumps(self.log, sort_keys=True))
        self.invoke()


class ResearchRoutes(unittest.TestCase):
    def test_research_table_and_public_decisions_agree(self):
        router = SKILLS / "engineering-mode"
        self.assertIn("(references/research.md)", (router / "SKILL.md").read_text())
        guide = router / "references/research.md"
        rows = re.findall(r"^\| [^|]+ \| `([\w-]+)` \|", guide.read_text(), re.MULTILINE)
        cases = json.loads((ROOT / "tests/routing/cases.json").read_text())
        keys = ("comet ruler spiral beads grid grove foil ember ballot orbit ink slalom dune lens plum tulip "
                "osier cairn topaz agate basalt cello quill onyx ashlar larch duff petal amble granite cirrus "
                "flint plume elm oyster lacquer vellum glade finch cedar viola hazel lake ridge "
                "thimble crane quartz beacon clover penny maple garnet spindle cameo rowan coral glider moss pebble spruce acorn topiary "
                "chisel linden tapestry marigold satin flax marble teapot pewter dahlia velvet thistle").split()
        self.assertCountEqual(rows, [cases[k]["route_groups"]["recommend"][0] for k in keys])
        sources = [guide, router / "references/organization.md", router / "references/adaptation.md", router / "references/resilience.md", router / "references/interactions.md", router / "references/cybernetics.md", router / "references/science.md", router / "references/physics-limits.md",
                   router / "references/lattice-checks.md",
                   router / "references/spectral-weight.md", AUDIT / "references/records.md", AUDIT / "references/history.md",
                   SKILLS / "evaluate-reasoning-agents/references/replay.md",
                   SKILLS / "discover-conjectures/references/search.md",
                   SKILLS / "challenge-research/references/sharpness.md",
                   SKILLS / "write-research-papers/references/diagnostic.md",
                   SKILLS / "review-research-ethics/references/scope.md",
                   SKILLS / "prepare-research-submissions/references/rehearsal.md"]
        for source in [*sources, *(SKILLS / k / "SKILL.md" for k in rows)]:
            self.assertTrue(source.is_file(), f"Restore the research reference {source} or update the test path.")
            for link in re.findall(r"\]\(([^)]+)\)", source.read_text()):
                if link.startswith("https://"):
                    continue
                with self.subTest(source=source, link=link):
                    self.assertTrue((source.parent / link.partition("#")[0]).is_file(), "Repair the local research reference.")


if __name__ == "__main__":
    unittest.main()
