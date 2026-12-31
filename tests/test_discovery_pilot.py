"""Independent checks of one real isolated development pilot and its acceptance boundary."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

import discovery_pilot as pilot  # noqa: E402
from engine_io import key  # noqa: E402


def diagnostic(**options):
    # Bound process creation in tests of individual solver and reader decisions.
    return pilot._exercise(dict(pilot.example(), **options), pilot._search)["study"]


class DiscoveryPilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.request = pilot.example()
        with patch.object(pilot.subprocess, "run", wraps=subprocess.run) as spawn:
            cls.report = pilot.run(cls.request)
            cls.launches = spawn.call_args_list

    def test_solver_processes_are_isolated_and_projected(self):
        result = self.report["study"]
        self.assertEqual(len(self.launches), 21)
        self.assertEqual(len({c.kwargs["cwd"] for c in self.launches}), 21)
        for launch, event in zip(self.launches[:18], result["exposures"], strict=True):
            self.assertEqual(launch.args[0], [sys.executable, "-IBS", str(pilot.SCRIPT), "--solve"])
            self.assertEqual(launch.kwargs["env"], {})
            self.assertFalse(launch.kwargs.get("shell", False))
            packet = json.loads(launch.kwargs["input"])
            self.assertEqual(set(packet), {"question", "cards", "horizon"})
            self.assertEqual(set(packet["question"]), {"edges", "start", "goal"})
            self.assertEqual(packet["horizon"], self.request["horizon"])
            catalog = [] if event["arm"] == "direct" else self.report["plan"]["catalog"]
            self.assertEqual(set(packet["cards"]), set(catalog + event["memory"]))
            self.assertEqual(key(catalog), event["catalog"])
            self.assertNotIn(b"reference", launch.kwargs["input"])
            self.assertNotIn(b"control", launch.kwargs["input"])

    def test_full_direct_removes_depth_limit_under_same_tariff(self):
        report = self.report
        aux = report["auxiliary"]
        self.assertTrue(aux["within_budget"] and aux["accepted"] and aux["matches_or_beats_growing"])
        self.assertEqual(aux["answer_delta"], 0)
        self.assertLess(aux["paid_delta"], 0)
        self.assertEqual(aux["budget"], report["plan"]["budget"])
        self.assertEqual(aux["paid"], sum(sum(row["costs"].values()) for row in aux["events"]))
        self.assertLessEqual(aux["paid"], aux["budget"])
        tasks = report["plan"]["units"][0]["tasks"]
        for launch, task, entry in zip(self.launches[18:], tasks, aux["ledger"], strict=True):
            packet = json.loads(launch.kwargs["input"])
            self.assertEqual(packet["question"], json.loads(task["question"]))
            self.assertEqual(packet["cards"], {})
            self.assertEqual(packet["horizon"], len(packet["question"]["edges"]))
            self.assertEqual(len(entry["attempts"]), 1)
            self.assertIsNone(entry["attempts"][0]["via"])
            self.assertEqual(entry["attempts"][0]["trace"][-1], packet["question"]["goal"])
        self.assertGreater(len(aux["ledger"][-1]["attempts"][0]["trace"])-1, self.request["horizon"])
        corrected = pilot._exercise(dict(self.request, correction=True), pilot._search)["auxiliary"]
        self.assertEqual(corrected["answer_delta"], 1)
        self.assertTrue(corrected["matches_or_beats_growing"])
        self.assertEqual(corrected["events"][1]["withdrawn"], [corrected["events"][0]["receipt"]])

    def test_finite_chain_with_unrelated_controls(self):
        result = self.report["study"]
        self.assertEqual(result["primary"]["accepted"], {"direct": 0, "static": 0, "one-generation": 0, "growing": 1})
        self.assertEqual(result["primary"]["dependent_wins"], 1)
        self.assertIsNone(result["prospective_score"])
        self.assertFalse(self.report["grants_reuse"])
        self.assertEqual(result["exposure"], "development")
        unit = result["units"][0]
        self.assertEqual(unit["arms"]["growing"]["receiving_uses"], [])
        self.assertEqual(unit["arms"]["growing"]["fields_on_path"], 3)
        self.assertEqual(unit["arms"]["one-generation"]["statuses"], ["accepted", "failed", "failed"])
        for cut in unit["cuts"]:
            hold, lost, sham = [cut["branches"][k] for k in ("hold", "drop", "control")]
            self.assertTrue(cut["loss"])
            self.assertTrue(hold["accepted"] and sham["accepted"])
            self.assertFalse(lost["accepted"])
            self.assertEqual(len(lost["removed"]), len(sham["removed"]))
            self.assertTrue(set(lost["removed"]).isdisjoint(sham["removed"]))
            self.assertEqual(len(lost["removed"]), 2 - cut["parent"])

    def test_meter_recounts_trace_and_failed_fallback(self):
        report = self.report
        result = report["study"]
        for entry, row, view in zip(report["ledger"], result["transcript"]["events"], result["exposures"], strict=True):
            attempts = entry["attempts"]
            trace_items = sum(len(a["trace"]) for a in attempts)
            costs = row["costs"]
            self.assertEqual(costs["search"], trace_items + sum(a["via"] is not None for a in attempts))
            self.assertEqual(costs["failures"], len(row["failures"]))
            self.assertLessEqual(sum(costs.values()), view["budget"])
            self.assertGreater(costs["readback"], 0)
            if row["status"] == "failed":
                self.assertIsNone(attempts[-1]["via"])
                self.assertEqual(len(attempts[-1]["trace"]), self.request["horizon"]+1)
                self.assertEqual(len(row["failures"]), len(attempts))
        self.assertTrue(result["primary"]["all_within_budget"])

    def test_reader_replays_without_relaunch_and_excludes_timing(self):
        with patch.object(pilot, "_isolated", side_effect=AssertionError("replay must consume original work")):
            result = pilot.run(dict(op="replay", request=self.request, report=self.report))
            later = pilot.replay(self.request, dict(self.report, elapsed_ns=0))
        self.assertEqual(result, later)
        self.assertEqual(result["attempts"], 18)
        self.assertEqual(result["auxiliary_attempts"], 3)
        self.assertFalse(result["elapsed_verified"])
        self.assertFalse(result["grants_reuse"])

    def test_wider_common_horizon_permits_rediscovery_and_direct_success(self):
        for horizon, expected in ((2, (0, 0, 0, 0)), (6, (0, 0, 0, 1)), (11, (0, 0, 1, 1)),
                                  (14, (0, 1, 1, 1)), (15, (1, 1, 1, 1))):
            with self.subTest(horizon=horizon):
                result = diagnostic(horizon=horizon)
                self.assertEqual(tuple(result["primary"]["accepted"].values()), expected)
                self.assertEqual(result["primary"]["dependent_wins"], int(horizon == 6))
                if horizon == 11:
                    branch = result["units"][0]["cuts"][1]["branches"]["drop"]
                    self.assertTrue(branch["accepted"])
                    self.assertEqual(len(branch["regenerated"]), 1)
                    self.assertGreater(branch["costs"]["recovery"], 0)

    def test_relabeling_and_span_keep_the_instrument_sensitive(self):
        for seed, span in ((0, 3), (43, 8), (83, 24)):
            result = diagnostic(seed=seed, span=span, horizon=span+1)
            self.assertEqual(result["primary"]["dependent_wins"], 1)
            self.assertTrue(result["primary"]["all_within_budget"])

    def test_correction_keeps_work_and_removes_all_dependent_products(self):
        out = diagnostic(correction=True)
        arm = out["units"][0]["arms"]["growing"]
        self.assertEqual(arm["statuses"], ["accepted", "accepted", "failed"])
        self.assertEqual(arm["corrections"], 1)
        self.assertEqual(arm["live"], [])
        self.assertGreater(arm["costs"]["correction"], 0)
        self.assertEqual(out["primary"]["dependent_wins"], 0)
        terminal = next(v for v in out["exposures"] if v["arm"] == "growing" and v["stage"] == 2)
        self.assertEqual(terminal["memory"], [])

    def test_independent_reader_detects_a_forged_path_and_a_skipped_fallback(self):
        broken = deepcopy(self.report)
        attempt = broken["ledger"][0]["attempts"][0]
        attempt["trace"].pop(1)
        with self.assertRaisesRegex(ValueError, "connected trace"):
            pilot.replay(self.request, broken)
        broken = deepcopy(self.report)
        failed = next(item for item in broken["ledger"] if len(item["attempts"]) > 1)
        failed["attempts"].pop()
        with self.assertRaisesRegex(ValueError, "omitted direct"):
            pilot.replay(self.request, broken)
        with patch.object(pilot, "_shortcuts", return_value=[]):
            with self.assertRaisesRegex(ValueError, "frozen order"):
                diagnostic()

    def test_untrusted_summaries_cannot_replace_submissions(self):
        for edit in (lambda d: d["ledger"].pop(),
                     lambda d: d["auxiliary"].update(matches_or_beats_growing=False),
                     lambda d: d["auxiliary"]["ledger"].pop(),
                     lambda d: d["auxiliary"]["ledger"][-1]["attempts"][0]["trace"].pop(1),
                     lambda d: d["auxiliary"]["events"][1]["costs"].update(search=0),
                     lambda d: d["auxiliary"].update(budget=99999),
                     lambda d: d["study"]["primary"].update(delta=0),
                     lambda d: d["study"]["transcript"]["events"][0]["costs"].update(search=0),
                     lambda d: d["plan"]["pins"].update(fallback=key("weakened"))):
            broken = deepcopy(self.report)
            edit(broken)
            with self.assertRaisesRegex(ValueError, "NYE-PILOT-01"):
                pilot.replay(self.request, broken)

    def test_decline_unsupported_inputs_before_spawn(self):
        with patch.object(pilot, "_isolated", side_effect=AssertionError("unexpected worker")):
            for bad in (dict(seed=-1), dict(seed=True), dict(span=25), dict(span=2), dict(horizon=0),
                        dict(correction=1), dict(script="arbitrary"), dict(schema=2), dict(exposure="prospective")):
                with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "NYE-PILOT-01"):
                    pilot.run(dict(self.request, **bad))

    def test_worker_start_failure_withholds_evidence(self):
        with patch.object(pilot.subprocess, "run", side_effect=subprocess.TimeoutExpired("pilot", 10)):
            with self.assertRaisesRegex(ValueError, "Score withheld"):
                pilot.run(self.request)


if __name__ == "__main__":
    unittest.main()
