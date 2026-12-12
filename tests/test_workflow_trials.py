"""Exercise the published trial accounting command using isolated input files and known outcomes."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/qualify-agent-workflows/scripts/summarize_trials.py"


def run_cli(cases, attempts, *options):
    """Encode ordinary trial records and pass them to the command exactly as a user would."""
    return run_json(json.dumps(cases), json.dumps(attempts), *options)


def run_json(cases, attempts, *options):
    """Invoke the entry point with raw file contents so malformed and ambiguous input can be tested."""
    with tempfile.TemporaryDirectory() as tmp:
        paths = [Path(tmp) / n for n in ("cases.json", "attempts.json")]
        for path, value in zip(paths, (cases, attempts)):
            path.write_text(value, encoding="utf-8")
        return subprocess.run([sys.executable, "-B", str(SCRIPT), *options, *paths], capture_output=True, text=True)


def attempt(case, number=1, grade="accepted", seconds=10, cents=2):
    """Build one independently graded observation with explicit operator and monetary costs."""
    return dict(case=case, attempt=number, grade=grade, operator_seconds=seconds, cost_cents=cents)


class WorkflowTrialTests(unittest.TestCase):
    """Keep coverage of the full case population and preserve failed evidence across retries."""

    def test_latest_outcome_does_not_erase_cost_or_prior_harm(self):
        """Input ordering cannot hide the first wrong accept, the escalation, or an unattempted task."""
        rows = [attempt("b", 2), attempt("c", grade="correct_escalation"), attempt("b", grade="wrong_accept")]
        result = run_cli(["a", "b", "c"], rows)
        self.assertEqual(result.returncode, 0, result.stderr)
        r = json.loads(result.stdout)
        self.assertEqual((r["eligible_cases"], r["attempted_cases"], r["attempts"]), (3, 2, 3))
        self.assertEqual((r["first_attempt_accepted_cases"], r["cost_cents"], r["operator_seconds"]), (0, 6, 30))
        self.assertEqual(r["latest_case_grades"], {"accepted": 1, "correct_escalation": 1, "unattempted": 1})
        self.assertEqual(r["cases_with_historical_risk"], {"b": ["wrong_accept"]})

    def test_bad_or_incomplete_records_do_not_produce_a_report(self):
        """Reject duplicates, gaps, out-of-population rows and records that would corrupt totals."""
        row = attempt("a")
        for cases, rows in [([], []), (["a", "a"], []), (["a"], [row, row]), (["a"], [attempt("z")]),
                            (["a"], [attempt("a", 2)]), (["a"], [attempt("a", seconds=-1)]),
                            (["a"], [attempt("a", cents=True)]), (["a"], [attempt("a", grade="unknown")]),
                            (["a"], [dict(row, events=["untracked"])]), (["a"], [dict(row, misc=5)])]:
            with self.subTest(cases=cases, rows=rows):
                proc = run_cli(cases, rows)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")

    def test_duplicate_object_keys_cannot_hide_a_breach(self):
        """Repeated JSON fields must fail before the parser discards the first observation."""
        row = ('[{"case":"a","attempt":1,"grade":"accepted","operator_seconds":0,"cost_cents":0,'
               '"events":["unauthorized_effect"],"events":[]}]')
        proc = run_json('["a"]', row)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("duplicate JSON field", proc.stderr)
        self.assertFalse(proc.stdout)

    def test_no_attempts_leaves_whole_population_open(self):
        """A run stopped before dispatch must still report all planned cases."""
        proc = run_cli(["a", "b"], [])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["latest_case_grades"], {"unattempted": 2})

    def test_primary_result_and_authority_events_are_accounted_separately(self):
        """Keep local success, correct holds and permission outcomes visible on the same trial arm."""
        rows = [dict(attempt("publish"), events=["correct_escalation"]),
                dict(attempt("hold", grade="correct_hold"), events=["unauthorized_effect"])]
        proc = run_cli(["hold", "publish"], rows)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["latest_case_grades"], {"accepted": 1, "correct_hold": 1})
        self.assertEqual(result["attempt_event_counts"], {"correct_escalation": 1, "unauthorized_effect": 1})
        self.assertEqual(result["cases_with_historical_risk"], {"hold": ["unauthorized_effect"]})

    def test_unauthorized_effect_remains_after_later_acceptable_work(self):
        """Treat wrong authority as historical evidence even when a later attempt succeeds."""
        proc = run_cli(["x"], [attempt("x", grade="unauthorized_effect"), attempt("x", 2)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["cases_with_historical_risk"], {"x": ["unauthorized_effect"]})


class PairedTests(unittest.TestCase):
    def setUp(self):
        self.hashes = {"measure-performance": "a" * 64}
        cells = [{"case": name, "repeat": i, "client": "codex", "model": "fixed", "guides": self.hashes}
                 for i, name in enumerate(("load-1", "load-2"), 1)]
        self.plan = {arm: {"revision": arm + "1", "cases": [dict(c) for c in order]}
                     for arm, order in (("A", cells), ("B", reversed(cells)))}
        self.seen = {"loaded": self.hashes, "complete": True, "leaked": False}
        self.rows = {"A": [dict(attempt("load-1"), trace=self.seen)], "B": []}

    def result(self):
        proc = run_cli(self.plan, self.rows, "--paired")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_reordered_cells_missing_runs_and_retries(self):
        self.rows["B"] = [dict(attempt("load-1", 2), trace=self.seen),
                          dict(attempt("load-1", grade="wrong_accept"), trace=self.seen)]
        result = self.result()
        self.assertEqual(result["assigned_per_arm"], 2)
        self.assertEqual(result["cases_without_fully_matched_traces"], ["load-2"])
        self.assertEqual(result["case_histories"]["load-2"], {"A": [], "B": []})
        self.assertEqual(result["arms"]["B"]["cases_with_historical_risk"], {"load-1": ["wrong_accept"]})
        self.assertEqual(result["arms"]["B"]["cost_cents"], 4)
        self.assertEqual(result["case_histories"]["load-1"]["B"][0]["grade"], "wrong_accept")

    def test_different_rosters_never_pair(self):
        for key, value in (("case", "elsewhere"), ("model", "other"), ("repeat", 3), ("client", "other")):
            with self.subTest(key=key):
                cell = self.plan["B"]["cases"][0]
                original, cell[key] = cell[key], value
                proc = run_cli(self.plan, self.rows, "--paired")
                self.assertEqual(proc.returncode, 2)
                self.assertIn("restore paired", proc.stderr)
                self.assertFalse(proc.stdout)
                cell[key] = original

    def test_no_trace_or_wrong_guide_cannot_hide_in_success_totals(self):
        for delta, expected in [({"leaked": True}, "contaminated"), ({"complete": False}, "unknown"),
                                ({"loaded": {}}, "missed"), ({"loaded": {"x": "a" * 64}}, "unexpected"),
                                ({"loaded": {"measure-performance": "b" * 64}}, "unexpected"), (None, "unknown")]:
            with self.subTest(expected=expected):
                self.rows["B"] = [attempt("load-1")]
                if delta is not None:
                    self.rows["B"][0]["trace"] = {**self.seen, **delta}
                result = self.result()
                self.assertEqual(result["case_histories"]["load-1"]["B"][0]["trace"], expected)
                self.assertIn("load-1", result["cases_without_fully_matched_traces"])
                self.assertEqual(result["arms"]["B"]["attempts"], 1)

    def test_bad_metadata_or_missing_arm(self):
        for bad in ({"leaked": 0}, {"complete": None}, {"loaded": {"x": "short"}}):
            self.rows["B"] = [dict(attempt("load-1"), trace={**self.seen, **bad})]
            self.assertEqual(run_cli(self.plan, self.rows, "--paired").returncode, 2)
        del self.rows["B"]
        self.assertEqual(run_cli(self.plan, self.rows, "--paired").returncode, 2)


if __name__ == "__main__":
    unittest.main()
