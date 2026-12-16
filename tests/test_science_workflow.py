"""Independent public-interface checks on bounded claims and multiworker evidence."""

from fractions import Fraction
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
EXAMPLES = SKILLS / "engineering-mode/examples"
STAT = "control-statistical-error"
MODEL = "verify-computational-models"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def example(skill):
    return [json.loads((SKILLS / skill / "examples" / (name + ".json")).read_text())
            for name in ("problem", "evidence")]


class ScienceWorkflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def invoke(self, name, p, e, expected="verified", *extra):
        for path, obj in (("p", p), ("e", e)):
            (self.work / path).write_text(obj if isinstance(obj, str) else json.dumps(obj))
        proc = subprocess.run([sys.executable, "-IB", RUNNER, name, "p", "e", *extra],
                              text=True, cwd=self.work, capture_output=True, timeout=15)
        self.assertEqual(proc.returncode, {"verified": 0, "invalid": 2}.get(expected, 1),
                         proc.stderr + proc.stdout[:500])
        if expected == "invalid":
            self.assertNotIn("Traceback", proc.stderr)
            self.assertFalse(proc.stdout)
            return proc.stderr
        report = json.loads(proc.stdout)
        self.assertEqual(report["status"], expected)
        self.assertEqual(report["problem_sha256"], sha(self.work / "p"))
        self.assertEqual(report["evidence_sha256"], sha(self.work / "e"))
        self.assertEqual(report["runner_sha256"], sha(RUNNER))
        return report

    def test_client_pins_independent_from_the_proposed_encodings(self):
        def pins(value):
            dest = self.work / "goal.json"
            dest.write_text(json.dumps(value))
            return ("--goal", dest, "--expect-goal", sha(dest))

        plan, proof, goal = [json.loads((EXAMPLES / (name + ".json")).read_text())
                             for name in ("triangle", "witnesses", "triangle-goal")]
        args = pins(goal)
        verified = self.invoke("bundle", plan, proof, "verified", *args)
        self.assertEqual(verified["relations"][1]["result"], {"status": "verified", "cases": 8,
                         "nonempty_independent_sets": 3, "proper_two_colorings": 0,
                         "lp_optimum": "3/2", "domain": "one three-cycle"})
        plan["checks"].reverse()
        self.invoke("bundle", plan, proof, "verified", *args)
        other = {"variables": 3, "clauses": [[1], [-1]], "claim": "unsat"}
        plan["checks"][1]["problem"] = other
        held = self.invoke("bundle", plan, proof, "unresolved", *args)
        self.assertEqual(held["local"]["status"], "verified")
        self.assertIn("coverage: problem", str(held["unresolved"]))
        goal["checks"]["coverage"]["problem_sha256"] = runpy.run_path(str(RUNNER))["system_digest"](other)
        new = pins(goal)
        self.assertIn("goal digest changed", self.invoke("bundle", plan, proof, "invalid", *args))
        held = self.invoke("bundle", plan, proof, "unresolved", *new)
        self.assertIn("identical problems", str(held["unresolved"]))
        self.assertIn("three edges", str(held["unresolved"]))
        local = dict(goal, checks={"coverage": goal["checks"]["coverage"]}, relations=[])
        self.invoke("bundle", plan, proof, "verified", *pins(local))
        self.invoke("bundle", plan, proof, "invalid", *pins(dict(local, relations=[{"kind": "triangle"}])))
        self.invoke("bundle", plan, proof, "invalid", *pins(dict(local, relations=[{"kind": "all-graphs"}])))
        self.invoke("bundle", plan, proof, "invalid", "--goal", new[1])
        self.invoke("bundle", plan, proof, "invalid", *new, *new)

    def test_distinct_consumers_select_their_own_event_transfers(self):
        plan, proof, goal = [json.loads((EXAMPLES / (name + ".json")).read_text())
                             for name in ("network", "observations", "network-goal")]

        def consume(expected, question=goal):
            path = self.work / "question.json"
            path.write_text(json.dumps(question))
            return self.invoke("network", plan, proof, expected, "--goal", path, "--expect-goal", sha(path))

        self.assertEqual(len(consume("verified")["relations"]), 2)
        removed = plan["transfers"].pop()
        result = consume("unresolved")
        self.assertEqual(result["local"]["status"], "verified")
        self.assertIn("view to alternating", str(result["unresolved"]))
        consume("verified", dict(goal, relations=goal["relations"][:1]))
        plan.pop("transfers")
        self.assertEqual(len(consume("unresolved")["unresolved"]), 2)
        consume("verified", dict(goal, relations=[]))
        plan["checks"][3]["claim"]["partition"] = [0] * 16
        plan["transfers"] = [removed]
        digest = runpy.run_path(str(RUNNER))["system_digest"]
        goal["checks"]["view"]["problem_sha256"] = digest({"system": plan["system"], "claim": plan["checks"][3]["claim"]})
        result = consume("unresolved")
        self.assertIn("splits a block", str(result["unresolved"]))
        local = dict(goal, checks={"adjacent": goal["checks"]["adjacent"]}, relations=[])
        self.assertEqual(consume("verified", local)["local"]["status"], "refuted")
        plan["checks"][4]["claim"]["initial"] = 10
        self.assertIn("adjacent: problem", str(consume("unresolved", local)["unresolved"]))

    def test_all_installed_domains_with_their_own_inputs(self):
        names = sorted(runpy.run_path(str(RUNNER))["KINDS"])
        self.assertEqual(len(names), 30)
        for name in names:
            with self.subTest(name=name):
                report = self.invoke(name, *example(name))
                self.assertEqual(report["checker_sha256"], sha(SKILLS / name / "scripts/check.py"))
                self.assertEqual(report["skill"], name)
                self.assertTrue(report["details"])
                p, e = example(name)
                self.invoke(name, dict(p, unexpected=True), e, "invalid")
                self.invoke(name, p, dict(e, unexpected=True), "invalid")

    def test_file_replacement_cannot_change_code_under_recorded_digest(self):
        root = self.work / "engineering-mode/scripts"
        root.mkdir(parents=True)
        runner = root / "science.py"
        shutil.copy(RUNNER, runner)
        checker = self.work / MODEL / "scripts/check.py"
        checker.parent.mkdir(parents=True)
        checker.write_text('def check(p,e): return "unresolved", {"reason":"unknown"}')
        original = sha(checker)
        read = Path.read_bytes

        def change_after_read(path):
            data = read(path)
            if path == checker.resolve():
                path.write_text('def check(p,e): return "verified", {}')
            return data

        replay = runpy.run_path(str(runner))["replay"]
        with patch.object(Path, "read_bytes", change_after_read):
            result = replay(MODEL, {}, {})
        self.assertNotEqual(sha(checker), original)
        self.assertEqual((result["status"], result["checker_sha256"]), ("unresolved", original))

    def test_pins_and_strict_input(self):
        p, e = example(MODEL)
        receipt = self.invoke(MODEL, p, e)
        pins = ["--expect", receipt["problem_sha256"], "--expect-evidence", receipt["evidence_sha256"]]
        self.invoke(MODEL, p, e, "verified", *pins)
        for source in ('{"key":1,"key":0}', '{"x":NaN}', '{"x":1.0}', '[]', ' ' * 2097153):
            self.invoke(MODEL, source, e, "invalid")
        self.assertIn("problem digest", self.invoke(MODEL, dict(p, ceiling=1), e, "invalid", *pins))
        e["policy"][0][0] = 1
        self.assertIn("evidence digest", self.invoke(MODEL, p, e, "invalid", *pins))

    def test_exact_error_ledger_across_all_null_sequences(self):
        # Enumerate all length-five null streams, counting both looks on the same path.
        problem = {"alpha": "5/16", "streams": {"coin": [[3, "1/8"], [5, "3/16"]]}}
        universe = ["".join(x) for x in product("01", repeat=5)]
        checks, evidence = [], {}
        positives = 0
        for bits in universe:
            key = "s" + bits
            reject = bits.startswith("111") or bits.count("1") >= 4
            positives += reject
            checks.append(dict(id=key, skill=STAT, problem=problem))
            evidence[key] = dict(outcomes={"coin": bits}, reject=["coin"] if reject else [])
        result = self.invoke("bundle", dict(version=1, checks=checks), evidence)
        self.assertLessEqual(Fraction(positives, len(universe)), Fraction(problem["alpha"]))
        for bits in universe:
            rows = result["checks"]["s" + bits]["details"]["looks"]["coin"]
            for row in rows:
                n = row["n"]
                extreme = sum(x[:n].count("1") >= bits[:n].count("1") for x in universe)
                self.assertEqual(Fraction(row["p"]), Fraction(extreme, len(universe)))

    def test_wrong_promotions_and_unreported_work(self):
        p, e = example(STAT)
        self.invoke(STAT, p, dict(e, reject=["baseline", "alternative"]), "refuted")
        self.invoke(STAT, dict(p, alpha="1/21"), e, "unresolved")
        self.invoke(STAT, p, dict(e, reject=["baseline", "baseline"]), "invalid")
        self.invoke(STAT, p, dict(e, outcomes={"alternative": "111111"}), "invalid")
        self.invoke(STAT, p, dict(e, outcomes=dict(e["outcomes"], baseline="11111")), "invalid")
        p["streams"]["baseline"][0][0] = 8
        self.invoke(STAT, p, e, "invalid")

    def test_worst_policy_ever_hit_and_deadline(self):
        p, e = example(MODEL)
        # Enumerate policies and all equally likely draw pairs. State 2 is transient.
        hits = []
        for first, last in product(range(2), repeat=2):
            total = 0
            for a, b in product(range(4), repeat=2):
                middle = 1 if first else (2 if a == 0 else 3)
                total += middle == 2 or (middle == 1 and b < 3)
            hits.append(total)
        self.assertEqual(Fraction(self.invoke(MODEL, p, e)["details"]["maximum"]), Fraction(max(hits), 16))
        bad = {"policy": [[0] * 4] * 2}
        self.invoke(MODEL, p, bad, "unresolved")
        refuted = self.invoke(MODEL, dict(p, ceiling="1/2"), bad, "refuted")
        self.assertEqual(refuted["details"]["submitted"], "1/4")
        self.invoke(MODEL, p, {"policy": refuted["details"]["maximizing_policy"]})
        self.invoke(MODEL, dict(p, initial=2, horizon=0), {"policy": []}, "refuted")
        self.invoke(MODEL, dict(p, horizon=0, ceiling=0), {"policy": []})
        for change in (dict(denominator=5), dict(targets=[2,2]), dict(initial=False), dict(horizon=129)):
            self.invoke(MODEL, dict(p, **change), e, "invalid")

    def test_triangle_claim_survives_only_a_complete_bundle(self):
        plan, proof = [json.loads((EXAMPLES / f).read_text()) for f in ("triangle.json", "witnesses.json")]
        report = self.invoke("bundle", plan, proof)
        checks = report["checks"]
        self.assertEqual(set(checks), {"selection","exclusion","coverage","relaxation"})
        self.assertEqual(checks["relaxation"]["details"]["optimum"], "3/2")
        self.assertEqual(checks["coverage"]["details"]["cases"], 8)
        entries = {c["id"]: c["problem"] for c in plan["checks"]}
        self.assertEqual(entries["coverage"], entries["exclusion"])
        for x in product((0,1), repeat=3):
            for key, k in (("selection", 1), ("exclusion", 2)):
                legal = all(any(x[abs(i)-1] == (i > 0) for i in clause) for clause in entries[key]["clauses"])
                self.assertEqual(legal, k <= sum(x) <= 1)
        self.invoke("bundle", plan, dict(proof, extra={}), "invalid")
        self.invoke("bundle", plan, {"selection": proof["selection"]}, "invalid")
        self.invoke("bundle", dict(plan, checks=plan["checks"] * 2), proof, "invalid")
        proof["coverage"]["shards"].pop()
        held = self.invoke("bundle", plan, proof, "unresolved")
        self.assertEqual(held["checks"]["exclusion"]["status"], "verified")
        entries["selection"]["claim"] = "unsat"
        self.invoke("bundle", plan, proof, "refuted")

    def test_research_record_reopens_after_witness_revision(self):
        for f in EXAMPLES.glob("*.json"):
            shutil.copy(f, self.work / f.name)
        proc = subprocess.check_output([sys.executable, "-IB", RUNNER, "bundle", "triangle.json",
                                        "witnesses.json"], cwd=self.work)
        (self.work / "report.json").write_bytes(proc)
        audit = SKILLS / "audit-paper-claims/scripts/check_research.py"
        inspect = json.loads(subprocess.check_output([sys.executable, "-IB", audit, "inspect", "study.json"],
                                                      cwd=self.work))
        # Simulate an existing review solely to test invalidation of its fingerprint.
        review = {"claims":{"gap":inspect["claims"]["gap"]["sha256"]}, "differences":{}}
        (self.work / "review.json").write_text(json.dumps(review))
        cmd = [sys.executable, "-IB", audit, "check", "study.json", "review.json"]
        subprocess.check_call(cmd, cwd=self.work, stdout=subprocess.DEVNULL)
        (self.work / "witnesses.json").write_text("{}")
        result = subprocess.run(cmd, cwd=self.work, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["claims"]["gap"]["status"], "reopen")

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--skills":
        SKILLS = Path(sys.argv[2]).resolve()
        RUNNER = SKILLS / "engineering-mode/scripts/science.py"
        EXAMPLES = SKILLS / "engineering-mode/examples"
        del sys.argv[1:]
    unittest.main()
