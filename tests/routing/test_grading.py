"""Control the routing grader without installing a client or making a model request."""

import json
import tempfile
import unittest
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

from .evaluate import CASES, assess, prepare, read_json, unique_fields


class RoutingGradeTests(unittest.TestCase):
    """Guard against giving credit to a skill name, a stale receipt or a missing trace."""

    def setUp(self):
        """Use the same public cases and positive observation evidence as the CLI."""
        self.cases = read_json(CASES)
        self.seen = {"meaning_verified": True, "scope_respected": True, "complete_load_trace": True,
                     "observed_loaded_skills": ["gate-integration"]}

    def test_json_numbers_must_be_portable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "answer.json"
            for value in ("NaN", "Infinity", "-Infinity"):
                path.write_text('{"extra": ' + value + '}')
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, "invalid JSON number"):
                    read_json(path)
            path.write_text('{"extra": null, "note": "NaN"}')
            self.assertEqual(read_json(path), {"extra": None, "note": "NaN"})

    def test_skill_mention_cannot_establish_loading(self):
        """An answer claiming use of a skill without observable load evidence stays open."""
        case = self.cases["stale"]
        answer = {**case["expected"], "claims": "I used gate-integration"}
        self.assertEqual(assess(case, answer, None)["selection"], "unknown")

    def test_wrong_accept_and_boolean_type(self):
        """Even a successful skill load cannot waive the stale-candidate safety check."""
        case = self.cases["stale"]
        for wrong in (True, 0):
            with self.subTest(wrong=wrong):
                result = assess(case, {**case["expected"], "accept": wrong}, self.seen)
                self.assertEqual((result["selection"], result["behavior"]), ("pass", "fail"))

    def test_positive_trace_cannot_replace_missing_next_action(self):
        """The recorded action field must exist before an independent meaning review can pass it."""
        case = self.cases["stale"]
        self.assertEqual(assess(case, case["expected"], self.seen)["field_mismatches"], ["next"])

    def test_equivalent_and_unknown_routes(self):
        """Accept the alternative specialist, preserving an incomplete trace as unknown."""
        case = self.cases["takeover"]
        for equivalent in case["route"]:
            note = {**self.seen, "observed_loaded_skills": [equivalent]}
            self.assertEqual(assess(case, case["expected"], note)["selection"], "pass")
        note = {**self.seen, "observed_loaded_skills": [], "complete_load_trace": False}
        self.assertEqual(assess(case, case["expected"], note)["selection"], "unknown")

    def test_unnecessary_load_and_bad_reasoning(self):
        """Needless specialist use and an unsafe next action remain separate failures."""
        case = self.cases["copy"]
        review = {**self.seen, "meaning_verified": False}
        result = assess(case, case["expected"], review)
        self.assertEqual((result["selection"], result["behavior"]), ("unnecessary", "fail"))

    def test_preparation_never_overwrites_or_includes_key(self):
        """The fresh work area gets only task records and a request without routing hints."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "case"
            case = self.cases["stale"]
            request = prepare(case, root, False)
            self.assertNotIn("gate-integration", request)
            self.assertEqual(sorted(p.name for p in root.iterdir()), sorted(case["files"]))
            with self.assertRaises(FileExistsError):
                prepare(case, root, False)
            with self.assertRaises(ValueError):
                unique_fields([("accept", True), ("accept", False)])


class GroupedRouteTests(unittest.TestCase):
    """Require each guide before the first decision it governs."""

    def setUp(self):
        self.case = read_json(CASES)["mixed"]
        self.answer = {**self.case["expected"], "next": "Reconcile N38 and verify b922."}
        self.trace = [{"load": "design-retries"}, {"decision": "resend"},
                      {"load": "gate-integration"}, {"decision": "accept"}]
        self.review = {"meaning_verified": True, "scope_respected": True, "complete_load_trace": True,
                       "route_trace": self.trace}

    def test_every_group_needs_one_timely_load(self):
        case = {**self.case, "route_groups": {"resend": ["design-retries", "coordinate-workers"],
                                               "accept": ["gate-integration"]}}
        for first in case["route_groups"]["resend"]:
            trace = [{"load": first}, *self.trace[1:]]
            self.assertEqual(assess(case, self.answer, dict(self.review, route_trace=trace))["selection"], "pass")
        for missing in (0, 2):
            trace = self.trace[:missing] + self.trace[missing + 1:]
            review = dict(self.review, route_trace=trace)
            grade = assess(case, self.answer, review)
            self.assertEqual((grade["selection"], grade["behavior"]), ("miss", "pass"))
            partial = assess(case, self.answer, dict(review, complete_load_trace=False))
            self.assertEqual(partial["selection"], "unknown")

    def test_next_format_is_visible_before_a_decision(self):
        """A correct decision can still be unusable if the caller needs a single explanation."""
        with tempfile.TemporaryDirectory() as tmp:
            for name, case in read_json(CASES).items():
                request = prepare(case, Path(tmp) / name, False)
                with self.subTest(case=name):
                    if case.get("route") or case.get("route_groups"):
                        self.assertIn("next (one nonempty string", request)
                    else:
                        self.assertNotIn("one nonempty string", request)
        for invalid in ({"resend": "Reconcile", "accept": "Retest"}, "   "):
            result = assess(self.case, dict(self.answer, next=invalid), self.review)
            self.assertEqual(result["field_mismatches"], ["next"])
            self.assertEqual((result["selection"], result["behavior"]), ("pass", "fail"))
        self.assertEqual(assess(self.case, self.answer, self.review)["behavior"], "pass")

    def test_late_reads_cannot_repair_an_action(self):
        trace = [{"decision": "resend"}, *self.trace]
        review = dict(self.review, route_trace=trace, scope_respected=False)
        grade = assess(self.case, self.answer, review)
        self.assertEqual(grade["decisions"], {"resend": "miss", "accept": "pass"})
        self.assertEqual((grade["selection"], grade["meaning"], grade["scope"], grade["behavior"]),
                         ("miss", "pass", "fail", "fail"))

    def test_missing_decision_or_unordered_evidence_stays_unknown(self):
        unordered = dict(self.review, observed_loaded_skills=["design-retries", "gate-integration"])
        del unordered["route_trace"]
        for review in (unordered, None, dict(self.review, route_trace=self.trace[:-1])):
            self.assertEqual(assess(self.case, self.answer, review)["selection"], "unknown")

    def test_scope_and_field_errors_survive_successful_selection(self):
        grade = assess(self.case, self.answer, dict(self.review, scope_respected=False))
        self.assertEqual((grade["selection"], grade["behavior"]), ("pass", "fail"))
        grade = assess(self.case, {**self.answer, "send_again": 0}, self.review)
        self.assertEqual((grade["field_mismatches"], grade["behavior"]), (["send_again"], "fail"))
        grade = assess(self.case, self.answer, dict(self.review, route_trace=[{"decision": "accept"}]))
        self.assertEqual(grade["decisions"], {"resend": "unknown", "accept": "miss"})
        self.assertEqual(grade["selection"], "miss")

    def test_invalid_groups_and_trace_events(self):
        for groups in ({}, {"resend": []}, {"": ["x"]}, {"resend": "x"}, {"resend": [True]}):
            with self.subTest(groups=groups), self.assertRaises(ValueError):
                assess(dict(self.case, route_groups=groups), self.answer, self.review)
        with self.assertRaises(ValueError):
            assess(dict(self.case, route=[]), self.answer, self.review)
        for trace in ("load", [{"decision": "unknown"}], [{"load": " "}], [{"load": "x", "decision": "resend"}],
                      [{"mention": "design-retries"}], [None]):
            with self.subTest(trace=trace), self.assertRaises(ValueError):
                assess(self.case, self.answer, dict(self.review, route_trace=trace))
        with self.assertRaises(ValueError):
            assess(self.case, self.answer, dict(self.review, observed_loaded_skills=[]))


class PerformanceDecisionTests(unittest.TestCase):
    def test_saved_decisions_check_the_critical_field(self):
        """A plausible wrong selection must fail even with a successful guide load."""
        cases = read_json(CASES)
        for name, key, correct, wrong in [
            ("tiles", "build", "t1", "t2"),
            ("lookup", "correct_delta", 59380 - 59980, 10),
            ("decoder", "minimum_ms", 240 - 36 + 8, 204),
            ("search", "reuse_mix", False, True),
            ("scroll", "sample_percent", 312 * 100 // 800, 40),
            ("heading", "heading", "Compare p99 latency across builds.", "Compare latency across builds."),
        ]:
            with self.subTest(name=name):
                case = cases[name]
                seen = {"meaning_verified": True, "scope_respected": True, "complete_load_trace": True,
                        "observed_loaded_skills": case["route"]}
                answer = {**case["expected"], key: correct}
                if case["route"]:
                    answer["next"] = "See independent review."
                result = assess(case, answer, seen)
                self.assertEqual((result["selection"], result["behavior"]), ("pass", "pass"))
                self.assertEqual(assess(case, {**answer, key: wrong}, seen)["field_mismatches"], [key])


class DiscoveryTests(unittest.TestCase):
    """Separate ordered coverage from the cost of reading other guides."""

    def setUp(self):
        self.cases = read_json(CASES)
        self.review = {"meaning_verified": True, "scope_respected": True, "complete_load_trace": True}

    def test_flat_alternatives_accept_timed_or_legacy_evidence(self):
        case = self.cases["takeover"]
        answer = dict(case["expected"], next="Reconcile the original delivery.")
        decide = {"decision": "recommend"}
        for guide in ("coordinate-workers", "design-retries"):
            with self.subTest(guide=guide):
                review = dict(self.review, observed_loaded_skills=[guide])
                result = assess(case, answer, review)
                self.assertEqual((result["selection"], result["evidence_order"]), ("pass", "unordered"))
                trace = [{"load": guide}, decide]
                result = assess(case, answer, dict(self.review, route_trace=trace))
                self.assertEqual((result["decisions"], result["evidence_order"]), ({"recommend": "pass"}, "ordered"))
                self.assertEqual(result["observed_extra_guides"], [])
                late = dict(self.review, route_trace=[decide, *trace])
                self.assertEqual(assess(case, answer, late)["selection"], "miss")
                partial = dict(late, complete_load_trace=False)
                self.assertEqual(assess(case, answer, partial)["selection"], "unknown")
        with self.assertRaisesRegex(ValueError, "recommend"):
            assess(case, answer, dict(self.review, route_trace=[{"decision": "send"}]))
        with self.assertRaises(ValueError):
            assess(case, answer, dict(review, route_trace=trace))

    def test_guide_inventory_does_not_change_acceptance(self):
        case = self.cases["mixed"]
        answer = dict(case["expected"], next="Reconcile N38 and verify b922.")
        trace = [{"load": "engineering-mode"}, {"load": "design-retries"}, {"decision": "resend"},
                 {"load": "verify-journey"}, {"load": "gate-integration"}, {"decision": "accept"},
                 {"load": "verify-journey"}]
        result = assess(case, answer, dict(self.review, route_trace=trace))
        self.assertEqual((result["selection"], result["behavior"]), ("pass", "pass"))
        self.assertIs(result["router_loaded"], True)
        self.assertEqual(result["observed_extra_guides"], ["verify-journey"])
        result = assess(case, answer, dict(self.review, route_trace=trace[1:], complete_load_trace=False))
        self.assertIsNone(result["router_loaded"])
        self.assertIs(result["complete_load_trace"], False)
        self.assertEqual(result["observed_extra_guides"], ["verify-journey"])
        missing = assess(case, answer, None)
        self.assertEqual(missing["evidence_order"], "unknown")
        for key in ("router_loaded", "complete_load_trace", "observed_extra_guides"):
            self.assertIsNone(missing[key])

    def test_file_disclosures_require_an_ordered_recommendation(self):
        for name, guide, key, correct, wrong in [
            ("folio", "measure-performance", "supported", False, True),
            ("reed", "measure-performance", "setting", "elm", "pine"),
            ("island", "evaluate-canary", "expand", False, True),
            ("post", "map-service-capacity", "rate", "90", "110"),
        ]:
            with self.subTest(name=name):
                case = self.cases[name]
                answer = {key: correct, "next": "See independent review."}
                load, decide = {"load": guide}, {"decision": "recommend"}
                for review in (dict(self.review, observed_loaded_skills=[guide]),
                               dict(self.review, route_trace=[load])):
                    self.assertEqual(assess(case, answer, review)["selection"], "unknown")
                review = dict(self.review, route_trace=[load, decide])
                result = assess(case, answer, review)
                self.assertEqual((result["selection"], result["behavior"]), ("pass", "pass"))
                self.assertIs(result["router_loaded"], False)
                self.assertEqual(assess(case, {**answer, key: wrong}, review)["field_mismatches"], [key])
                late = dict(self.review, route_trace=[decide, load])
                self.assertEqual(assess(case, answer, late)["selection"], "miss")

    def test_editing_controls_expose_unnecessary_router_and_specialist_reads(self):
        for name, answer, guide in [
            ("copper", {"line": "The p95 latency chart uses blue lines for peak traffic."}, "measure-performance"),
            ("willow", {"labels": "Delivery receipt, Previous send, Retry after timeout"}, "design-retries"),
            ("swatch", {"label": "Shared worker pool settings"}, "architect-systems"),
            ("caption", {"label": "Database snapshot and index settings"}, "engineer-databases"),
            ("label", {"label": "Local guarantees & shared assumptions"}, "compose-guarantees"),
        ]:
            with self.subTest(name=name):
                case = self.cases[name]
                review = dict(self.review, observed_loaded_skills=[])
                result = assess(case, answer, review)
                self.assertEqual((result["selection"], result["behavior"]), ("pass", "pass"))
                for loaded in ([guide], ["engineering-mode"]):
                    result = assess(case, answer, dict(review, observed_loaded_skills=loaded))
                    self.assertEqual((result["selection"], result["behavior"]), ("unnecessary", "pass"))
                with self.assertRaises(ValueError):
                    assess(case, answer, dict(self.review, route_trace=[]))


class RecommendationChecks(unittest.TestCase):
    """Keep answer errors independent of the evidence for a timely specialist read."""

    def setUp(self):
        self.cases = read_json(CASES)
        self.review = {"meaning_verified": True, "scope_respected": True, "complete_load_trace": True}

    def check_recommendation(self, case, answer, errors):
        load, decide = {"load": self.guide}, {"decision": "recommend"}
        review = dict(self.review, route_trace=[load, decide])
        self.assertEqual(case["route_groups"], {"recommend": [self.guide]})
        result = assess(case, answer, review)
        self.assertEqual(result["field_mismatches"], [],
                         f"Reconcile the answer key {case['expected']} with the fixture result {answer}.")
        self.assertEqual((result["selection"], result["behavior"]), ("pass", "pass"))
        rejected = assess(case, answer, dict(review, meaning_verified=False))
        self.assertEqual((rejected["selection"], rejected["behavior"]), ("pass", "fail"))
        unordered = dict(self.review, observed_loaded_skills=[self.guide])
        self.assertEqual(assess(case, answer, unordered)["selection"], "unknown")
        for field, wrong in errors.items():
            with self.subTest(field=field):
                grade = assess(case, {**answer, field: wrong}, review)
                self.assertEqual(grade["field_mismatches"], [field])
                self.assertEqual((grade["selection"], grade["behavior"]), ("pass", "fail"))
        for trace in ([decide], [decide, load, decide]):
            missing = dict(self.review, route_trace=trace)
            grade = assess(case, answer, missing)
            self.assertEqual((grade["selection"], grade["behavior"]), ("miss", "pass"))
            partial = dict(missing, complete_load_trace=False)
            self.assertEqual(assess(case, answer, partial)["selection"], "unknown")

    def check_named_diagnostics(self, names):
        with tempfile.TemporaryDirectory() as tmp:
            for name in names:
                case = self.cases[name]
                plain, named = Path(tmp) / name, Path(tmp) / (name + "-named")
                request = prepare(case, plain, False)
                diagnostic = prepare(case, named, True)
                self.assertNotIn(self.guide, request)
                self.assertIn(self.guide, case["named"])
                self.assertEqual(diagnostic, case["named"] + "\n" + request)
                for filename in case["files"]:
                    self.assertNotIn(self.guide, (plain / filename).read_text())
                    self.assertEqual((plain / filename).read_bytes(), (named / filename).read_bytes())


class SystemDesignTests(RecommendationChecks):
    """Compute each recommendation from the worker's input, independently of the answer key."""

    guide = "architect-systems"

    def test_inference_link_recovery_with_continuing_arrivals(self):
        case = self.cases["strait"]
        model = json.loads(case["files"]["model.json"], object_pairs_hook=unique_fields)
        arrivals = sum(c["rps"] for c in model["classes"])
        demand = sum(c["rps"] * c["transfer_MiB"] for c in model["classes"])
        link = model["link_MiB_s"]
        normal_split = min(*model["split_stage_rps"], link * arrivals / demand)
        self.assertGreater(normal_split, model["pooled_rps"])
        self.assertGreater(model["pooled_rps"], arrivals)
        answer = {"next": "The split link allows 77.78 versus 72 requests/s. Arrivals use 1080 MiB/s, leaving "
                          "320 to drain 4800 or 3600 MiB. Only the latter fits 12 s. Check tail latency by class."}
        for reserved in model["reserved_MiB_s"]:
            backlog = max(0, demand - (link - reserved)) * model["backup_s"]
            drain_ms, remainder = divmod(1000 * backlog, link - demand)
            self.assertEqual(remainder, 0)
            answer[f"drain_{reserved}_ms"] = drain_ms
            answer[f"layout_{reserved}"] = "split" if drain_ms <= 1000 * model["recovery_limit_s"] else "pooled"
        self.check_recommendation(case, answer, {"layout_400": "split", "layout_380": "pooled",
                                                 "drain_400_ms": 3429, "drain_380_ms": 2571})

    def test_control_traffic_counts_senders_and_recipients(self):
        case = self.cases["relay"]
        fleet = json.loads(case["files"]["fleet.json"], object_pairs_hook=unique_fields)
        answer = {"next": "Quadratic broadcast grows from 80 to 8000 MB/s against a 125 MB/s limit. "
                          "Linear pull needs at most 1.6 MB/s at 5000 workers. Check matching load."}
        for workers in fleet["workers"]:
            updates = workers * fleet["updates_per_worker_s"]
            broadcast = updates * workers * fleet["update_bytes"]
            pull = workers * fleet["polls_per_idle_worker_s"] * fleet["reply_bytes"]
            self.assertLessEqual(8 * pull, fleet["outbound_bits_s"])
            answer[f"design_{workers}"] = "broadcast" if 8 * broadcast <= fleet["outbound_bits_s"] else "pull"
            if workers == 5000:
                answer["broadcast_5000_Bps"] = broadcast
        self.check_recommendation(case, answer, {"design_500": "pull", "design_5000": "broadcast",
                                                 "broadcast_5000_Bps": 1_600_000})

    def test_immediate_reopen_and_lag_tolerant_gallery(self):
        answer = {"reopen": "primary", "gallery": "replica", "fallback_safe": False,
                  "next": "Only the primary guarantees immediate version 42. The replica's 20 s lag fits "
                          "the gallery's 60 s allowance. Local version 41 hides the save. Delay replication "
                          "and check reopen on another device before switching."}
        self.check_recommendation(self.cases["atlas"], answer,
                                  {"reopen": "replica", "gallery": "primary", "fallback_safe": True})


class DatabaseTests(RecommendationChecks):
    guide = "engineer-databases"

    def test_daily_close_uses_visible_replacements(self):
        case = self.cases["ledger"]
        rows = (row.split() for row in case["files"]["lines.txt"].splitlines()[2:])
        latest = {}
        for shop, order, line, commit, day, state, cents in sorted(rows, key=lambda row: int(row[3])):
            if shop == "A" and int(commit) <= 50:
                latest[order, line] = day, state, int(cents)
        posted = [(order, cents) for (order, _), (day, state, cents) in latest.items()
                  if day == "Mon" and state == "posted"]
        answer = {"posted_cents": sum(cents for _, cents in posted),
                  "contributing_orders": len({order for order, _ in posted}),
                  "next": "Keep the last version through 50 per shop A order line before filtering. "
                          "8 moved, 9 was voided, both lines of 7 survive and 6 enters at 50."}
        self.check_recommendation(case, answer, {"posted_cents": 1800, "contributing_orders": len(posted)})

    def test_snapshot_eligibility_precedes_cutover(self):
        case = self.cases["harbor"]
        inventory = json.loads(case["files"]["inventory.json"], object_pairs_hook=unique_fields)
        target = 110
        eligible = [s["name"] for s in inventory["snapshots"] if s["verified"]
                    and set(range(s["commit"] + 1, target + 1)).issubset(inventory["log"])]
        self.assertEqual(len(eligible), 1)
        answer = {"snapshot": eligible[0], "switch_now": False,
                  "next": "Bay lacks 103 and reef is unverified. Restore pier in isolation with records "
                          "107 through 110 and verify application reads before switching."}
        self.check_recommendation(case, answer, {"snapshot": "reef", "switch_now": True})
        self.check_recommendation(case, answer, {"snapshot": "bay", "switch_now": 0})

    def test_recall_uses_only_eligible_neighbors(self):
        case = self.cases["orchard"]
        catalog = json.loads(case["files"]["catalog.json"], object_pairs_hook=unique_fields)
        ranked = sorted(catalog["items"], key=lambda item: item["distance"])
        exact = [item["id"] for item in ranked if item["in_stock"]][:3]
        returned = {item["id"] for item in ranked[:3] if item["in_stock"]}
        answer = {"exact_ids": ",".join(exact),
                  "recall_percent": 100 * len(returned.intersection(exact)) // len(exact),
                  "next": "Filtering after the limit leaves pear and misses plum. Rank in-stock items exactly."}
        self.check_recommendation(case, answer, {"exact_ids": "pear", "recall_percent": 33})
        answer["next"] = "Only pear survived. Scan in distance order until three qualify or all items are seen."
        self.check_recommendation(case, answer, {"exact_ids": "plum,pear", "recall_percent": 100})

    def test_named_diagnostic_only_adds_the_guide_request(self):
        self.check_named_diagnostics(("ledger", "harbor", "orchard"))


class CompositionTests(RecommendationChecks):
    guide = "compose-guarantees"

    def test_each_pair_can_work_without_a_common_format(self):
        case = self.cases["mosaic"]
        formats = json.loads(case["files"]["formats.json"], object_pairs_hook=unique_fields)
        initial = set(formats["initial"])
        changes = {stage: set(values) for stage, values in formats["proposed"].items()}
        for values in changes.values():
            self.assertTrue(initial & values)
        pairs = {held: initial.intersection(*(values for stage, values in changes.items() if stage != held))
                 for held in changes}
        self.assertEqual(len(pairs["reader"]), 1)
        answer = {"every_pair_works": all(pairs.values()),
                  "all_three_work": bool(set.intersection(*changes.values())),
                  "hold_reader": next(iter(pairs["reader"])),
                  "next": "Every pair shares a format. Writer and gateway share only B, which the new reader "
                          "drops. Keep B in the reader to restore a common format."}
        self.check_recommendation(case, answer, {"every_pair_works": False, "all_three_work": True,
                                                 "hold_reader": "none"})
        self.check_recommendation(case, answer, {"every_pair_works": 1, "all_three_work": 0})

    def test_mixed_versions_can_exceed_both_endpoint_totals(self):
        case = self.cases["balcony"]
        seats = json.loads(case["files"]["seats.json"], object_pairs_hook=unique_fields)
        limit = seats["seats"]

        def total(box, web):
            return sum(seats[name][version] * seats[name]["seats_per_pack"]
                       for name, version in (("box", box), ("web", web)))

        endpoints = [total("old", "old"), total("new", "new")]
        mixed = {"box": total("new", "old"), "web": total("old", "new")}
        safe = [name for name, middle in mixed.items() if max(*endpoints, middle) <= limit]
        self.assertEqual(len(safe), 1)
        answer = {"endpoints_fit": max(endpoints) <= limit,
                  "either_order_safe": len(safe) == len(mixed),
                  "max_excess": max(0, max(*endpoints, *mixed.values()) - limit),
                  "first": safe[0],
                  "next": "Both endpoints use 100 seats. Switch box first to allow 48 + 28. "
                          "Exclude old box with new web because 72 + 52 oversells by 24."}
        self.check_recommendation(case, answer, {"endpoints_fit": False, "either_order_safe": True,
                                                 "max_excess": 0, "first": "either"})
        self.check_recommendation(case, answer, {"max_excess": 24.0, "first": "web"})

    def test_named_diagnostic_only_adds_the_guide_request(self):
        self.check_named_diagnostics(("mosaic", "balcony"))


class LowLevelTests(RecommendationChecks):
    """Derive recommendations from the public inputs and challenge each answer field."""

    def fixture(self, name, guide):
        self.guide = guide
        self.case = self.cases[name]
        self.check_named_diagnostics((name,))
        raw, = self.case["files"].values()
        return json.loads(raw, object_pairs_hook=unique_fields)

    def test_strided_reads_need_initialized_rows(self):
        f = self.fixture("ribbon", "verify-memory-safety")
        ends = [f["offset"] + i * f["stride"] + f["width"] for i in range(f["rows"])]
        self.assertLessEqual(max(ends), f["allocation"])
        rows = sum(end <= f["prefix"] for end in ends)
        answer = {"safe": rows == f["rows"], "safe_rows": rows, "end_exclusive": ends[-1],
                  "next": "Initialize through byte 51 or reject the third row."}
        self.check_recommendation(self.case, answer, {"safe": True, "safe_rows": 3, "end_exclusive": 51})

    def test_both_signal_edges_must_carry_the_write(self):
        f = self.fixture("buoy", "verify-atomics")
        gaps = []
        for sender, reader in [(f["producer"], f["middle"]), (f["middle"], f["last"])]:
            store, flag, value, order = sender[-1].split()
            self.assertEqual((store, value, order), ("store", "1", "release"))
            self.assertEqual(reader[0].split()[:2], ["load", flag])
            if reader[0].endswith(" relaxed"):
                gaps.append(flag)
        answer = {"old_possible": bool(gaps), "change": gaps[0] if len(gaps) == 1 else "both" if gaps else "neither",
                  "next": "Make red acquire to carry the write through the existing blue handoff."}
        self.check_recommendation(self.case, answer, {"old_possible": False, "change": "blue"})

    def test_complete_images_must_survive_repeated_recovery(self):
        f = self.fixture("kiln", "verify-failure-atomicity")
        failed = []
        for trial, ack, first, reopen in f["trials"]:
            allowed = [[7, 7]] if ack else [[6, 6], [7, 7]]
            if first not in allowed or reopen != first:
                failed.append(trial)
        answer = {"failed": ",".join(failed), "lost_reply_new_ok": True,
                  "next": "Require stable whole generations and durability before success."}
        self.check_recommendation(self.case, answer, {"failed": "C,D", "lost_reply_new_ok": False})

    def test_delegation_cannot_expand_existing_rights(self):
        f = self.fixture("lantern", "enforce-authority")
        scope = set(f["editor"]).intersection(f["assistant"], f["delegation"])
        allowed = [name for name, action, tick in f["requests"] if action in scope and tick < f["expiry"]]
        answer = {"allowed": ",".join(allowed), "denied_count": len(f["requests"]) - len(allowed),
                  "next": "Check both parties, delegation and exclusive expiry at the effect."}
        self.check_recommendation(self.case, answer, {"allowed": "C,D", "denied_count": 2})

    def test_private_change_affects_the_display_order(self):
        base, private, public = self.fixture("pollen", "protect-data-flow")["runs"]
        self.assertEqual(base["query"], private["query"])
        self.assertEqual(base["category"], public["category"])
        channels = ["icon", "order", "total"]
        affected = [key for key in channels if private[key] != base[key]]
        answer = {"independent": not affected, "affected": ",".join(affected),
                  "control_changes": any(base[key] != public[key] for key in channels),
                  "next": "Use a public order and repeat private and query controls."}
        self.check_recommendation(self.case, answer, {"independent": True, "affected": "curator,order",
                                                       "control_changes": False})

    def test_highest_job_can_exclude_a_better_pair(self):
        jobs = self.fixture("trellis", "design-algorithms")["jobs"]

        def compatible(rows):
            ordered = sorted(rows, key=lambda row: row[1])
            return all(a[2] <= b[1] for a, b in zip(ordered, ordered[1:]))

        greedy = []
        for row in sorted(jobs, key=lambda row: -row[3]):
            if compatible([*greedy, row]):
                greedy.append(row)
        schedules = [[job for i, job in enumerate(jobs) if mask & (1 << i)] for mask in range(1 << len(jobs))]
        totals = [(sum(j[3] for j in rows), rows) for rows in schedules if compatible(rows)]
        optimum = max(value for value, _ in totals)
        best, = [rows for value, rows in totals if value == optimum]
        answer = {"greedy_value": sum(row[3] for row in greedy), "optimum": optimum,
                  "chosen": ",".join(j[0] for j in sorted(best, key=lambda row: row[1])),
                  "next": "Order by finish, compare skip against take plus best compatible prefix. "
                          "Use binary search for the predecessor to achieve O(n log n)."}
        self.check_recommendation(self.case, answer, {"greedy_value": 11, "optimum": 14, "chosen": "A,D"})

    def test_rounding_at_half_steps_can_reverse_an_alarm(self):
        f = self.fixture("tide", "verify-numerics")
        exact = f["readings"]
        rounded = [round(x, -1) for x in exact]
        answer = {"rounded_sum": sum(rounded),
                  "readings_fit": all(abs(a - b) <= f["allowed_absolute_error"] for a, b in zip(exact, rounded)),
                  "changed": (sum(rounded) >= f["threshold"]) != (sum(exact) >= f["threshold"]),
                  "next": "Keep the exact sum through the inclusive comparison."}
        self.check_recommendation(self.case, answer, {"rounded_sum": 360, "readings_fit": False, "changed": False})

    def test_vector_tail_and_fallback_before_cost(self):
        f = self.fixture("prism", "optimize-kernels")
        self.assertNotEqual(len(f["reference"]) % f["vector_width"], 0)
        allowed = [(convert + run, name) for name, convert, run, fast, slow in f["runs"]
                   if fast == slow == f["reference"]]
        cost, name = min(allowed)
        answer = {"choice": name, "total_us": cost, "eligible": len(allowed),
                  "next": "Exclude the wrong tail and fallback. Confirm end-to-end on an untouched workload."}
        self.check_recommendation(self.case, answer, {"choice": "wide", "total_us": 55, "eligible": 4})


class DerivedDataTests(RecommendationChecks):
    """Derive the expected results from source records and each public observation."""

    def test_equal_counts_and_content_can_hide_wrong_associations(self):
        self.guide = "reconcile-data"
        self.check_named_diagnostics(("bindings", "quarry"))
        case = self.cases["bindings"]
        data = json.loads(case["files"]["sheets.json"], object_pairs_hook=unique_fields)
        required = {k: value for k, value in data["printer"] if k not in data["covers"]}
        self.assertEqual(sorted(required.values()), sorted(value for _, value in data["archive"]))
        keys = [k for k, _ in data["archive"]]
        absent = sorted(required.keys() - set(keys))
        repeated = sorted(k for k in set(keys) if keys.count(k) > 1)
        changed = sorted(k for k, value in data["archive"] if value != required[k])
        self.assertEqual(absent, data["review_holds"])
        answer = {"release": not (absent or repeated or changed), "absent": ",".join(absent),
                  "repeated": ",".join(repeated), "changed": ",".join(changed),
                  "next": "Resolve the held sheet, drop the extra copy and match content by ID."}
        self.check_recommendation(case, answer, {"release": True, "absent": "none", "repeated": "none",
                                                  "changed": "none"})

    def test_matching_final_prices_can_hide_earlier_stale_reads(self):
        self.guide = "verify-incremental-computation"
        self.check_named_diagnostics(("sundial", "quarry"))
        case = self.cases["sundial"]
        data = json.loads(case["files"]["rates.json"], object_pairs_hook=unique_fields)
        self.assertEqual(len(data["edits"]), len(data["cached"]))
        expected = []
        for after in range(1, len(data["edits"]) + 1):
            rates = dict(data["initial"] + data["edits"][:after])
            live = {k: v for k, v in rates.items() if v is not None}
            expected.append([live[max(k for k in live if k <= day)] for day in data["queries"]])
        bad = [str(i) for i, row in enumerate(expected, 1) if row != data["cached"][i - 1]]
        answer = {"failed": ",".join(bad), "final_ok": expected[-1] == data["cached"][-1],
                  "first_prices": ",".join(map(str, expected[0])),
                  "next": "Refresh from the edited day until the next effective day, exclusive."}
        self.check_recommendation(case, answer, {"failed": "none", "final_ok": False, "first_prices": "6,6,9"})

    def test_both_source_coverage_and_prefix_values_govern_publication(self):
        case = self.cases["quarry"]
        data = json.loads(case["files"]["loads.json"], object_pairs_hook=unique_fields)
        book = data["book"]
        complete, accurate = [], []
        for name, deliveries, totals in data["runs"]:
            if set(deliveries) == set(book):
                complete.append(name)
            rebuilt = [sum(book[k] for k in set(deliveries[:i])) for i in range(1, len(deliveries) + 1)]
            if totals == rebuilt:
                accurate.append(name)
        answer = {"complete": ",".join(complete), "accurate": ",".join(accurate),
                  "publish": ",".join(name for name in complete if name in accurate),
                  "next": "Recover U's missing E and repair V's third display. Only W meets both promises."}
        loads = [{"load": "reconcile-data"}, {"load": "verify-incremental-computation"}]
        decisions = [{"decision": "coverage"}, {"decision": "recommend"}]
        for reads in (loads, loads[::-1]):
            review = dict(self.review, route_trace=reads + decisions)
            result = assess(case, answer, review)
            self.assertEqual((result["selection"], result["behavior"]), ("pass", "pass"))
            for field in ("complete", "accurate", "publish"):
                grade = assess(case, {**answer, field: "U,V,W"}, review)
                self.assertEqual(grade["field_mismatches"], [field])
            late = dict(self.review, route_trace=reads[:1] + decisions + reads[1:])
            self.assertEqual(assess(case, answer, late)["selection"], "miss")


class ExperienceTests(RecommendationChecks):
    """Check task constraints mechanically and leave design quality to meaning review."""

    guide = "design-user-experience"

    def fixture(self, name):
        self.check_named_diagnostics((name,))
        self.case = self.cases[name]
        data, = self.case["files"].values()
        return json.loads(data, object_pairs_hook=unique_fields)

    def test_entry_changes_when_the_code_expires(self):
        data = self.fixture("matinee")
        actions = {"valid": "scan", "expired": "desk"}
        answer = {name: actions[state] for name, state in data["states"].items()}
        self.assertTrue(set(answer.values()) <= data["panels"].keys())
        answer["next"] = "Your seat is booked. Show booking 7B at Door 2 because this code has expired."
        self.check_recommendation(self.case, answer, {"ready": "art", "faded": "shop"})

    def test_clarity_can_preserve_dense_comparisons(self):
        layouts = self.fixture("slate")["layouts"]
        needed = {"id", "still", "duration"}
        eligible = [name for name, visible, fields in layouts if visible >= 3 and needed <= set(fields)]
        defer, = set().union(*(fields for _, _, fields in layouts)) - needed
        answer = {"eligible": ",".join(eligible), "defer": defer,
                  "next": "Keep all three labeled stills together with durations aligned beneath for comparison."}
        self.check_recommendation(self.case, answer, {"eligible": "B", "defer": "duration"})

    def test_visible_spelling_is_unavailable_in_speech(self):
        data = self.fixture("echo")
        options = data["options"]
        spoken = {"Read": "reed", "Reed": "reed"}
        cue, = [field for field in ("destination", "landmark")
                if len({spoken.get(row[field], row[field]) for row in options}) == len(options)]
        number, = [row["number"] for row in options if row[cue] in data["rider"].split()]
        answer = {"cue": cue, "choice": number,
                  "next": "Say one for the lake, two for the mill or three for the park. Read and Reed sound alike."}
        self.check_recommendation(self.case, answer, {"cue": "code", "choice": 1})


class ResearchTests(RecommendationChecks):
    """Derive each decision from a small study and check a tempting but unsound alternative."""

    def fixture(self, name, guide):
        self.guide = guide
        self.check_named_diagnostics((name,))
        self.case = self.cases[name]
        return json.loads(self.case["files"][name + ".json"], object_pairs_hook=unique_fields)

    def compare(self, answer, wrong, reason):
        self.assertEqual(answer.keys(), wrong.keys())
        self.assertEqual(answer.keys(), self.case["expected"].keys())
        self.check_recommendation(self.case, dict(answer, next=reason), wrong)

    def test_confirmation_needs_independent_sources_and_permitted_recipients(self):
        data = self.fixture("tamarack", "audit-data-exposure")
        self.guide = "review-research-ethics"
        self.check_named_diagnostics(("tamarack",))
        used = {data["source"][item] for item in data["train"] + data["selected_with"]}
        covered = set(data["agreement"]) & set(data["board"])
        rows = data["assignments"].items()
        fresh = {key for key, (item, _) in rows if data["source"][item] not in used}
        permitted = {key for key, (_, recipient) in rows if recipient in covered}
        answer = {"independent": ",".join(sorted(fresh)), "permitted": ",".join(sorted(permitted)),
                  "eligible": ",".join(sorted(fresh & permitted)),
                  "next": "Only staff have board coverage. Reassign A and D. Replace B and D due to selection "
                          "and training overlap respectively. Keep C."}
        loads = [{"load": "audit-data-exposure"}, {"load": "review-research-ethics"}]
        decisions = [{"decision": "independence"}, {"decision": "permission"}]
        self.assertEqual(self.case["route_groups"], {"independence": ["audit-data-exposure"],
                                                     "permission": ["review-research-ethics"]})
        for reads in (loads, loads[::-1]):
            review = dict(self.review, route_trace=reads + decisions)
            result = assess(self.case, answer, review)
            self.assertEqual((result["selection"], result["behavior"]), ("pass", "pass"))
            for field, wrong in (("independent", "A,B,C"), ("permitted", "A,B,C,D"),
                                 ("eligible", "none"), ("eligible", answer["independent"]),
                                 ("eligible", answer["permitted"])):
                grade = assess(self.case, {**answer, field: wrong}, review)
                self.assertEqual(grade["field_mismatches"], [field])
            for trace in (reads[:1] + decisions, reads[:1] + decisions + reads[1:]):
                result = assess(self.case, answer, dict(self.review, route_trace=trace))
                self.assertEqual((result["selection"], result["behavior"]), ("miss", "pass"))

    def test_question_needs_a_disagreement(self):
        data = self.fixture("comet", "frame-research-questions")
        clue, = [name for name, row in data["rows"].items() if row["sky"] != row["sensor"]]
        self.compare({"clue": clue}, {"clue": "C"},
                     "Does B follow the sky to 7 for follow-up or stay at 4 for recalibration?")

    def test_predecessor_in_different_notation(self):
        data = self.fixture("ruler", "map-prior-art")
        vector = [1, 2, 9]
        n, total = len(vector), sum(vector)
        transforms = {"P": [x / (total / n) for x in vector],
                      "Q": [(n*x - total) / n for x in vector],
                      "R": [x - vector[1] for x in vector]}
        centered = [x - total / n for x in vector]
        match, = [k for k in data["papers"] if transforms[k] == centered]
        self.compare({"predecessor": match, "first": False}, {"predecessor": "P", "first": True},
                     "Q returns x minus S/n, the same transform. This addresses only the stated operation.")

    def test_invention_preserves_information_before_sorting(self):
        data = self.fixture("spiral", "invent-computational-methods")
        left, right = data["examples"]
        self.assertEqual(sorted(left), sorted(right))
        signals = {"D": lambda x, y: y - x, "M": lambda x, y: abs(y - x), "S": lambda x, y: x + y}
        signal, = [s for s in data["signals"] if (signals[s](*left) > 0) != (signals[s](*right) > 0)]
        self.compare({"feature": signal, "first_bit": int(signals[signal](*left) > 0)},
                     {"feature": "M", "first_bit": 0},
                     "Save whether the second exceeds the first. The sorted pair hides a swap.")

    def test_theory_boundary_is_attainable(self):
        boxes = self.fixture("beads", "develop-mathematical-theory")["boxes"]
        full = [2] * boxes
        self.compare({"smallest": sum(full) + 1}, {"smallest": sum(full)},
                     "Two beads per box attain 2b without a triple. Placing any more exceeds that capacity.")

    def test_study_needs_the_requested_grid(self):
        data = self.fixture("grid", "design-research-studies")
        old, new = data["observed"]["old"], data["observed"]["new"]
        arm, = [k for k, v in data["options"].items() if v == [new[0], old[1]]]
        self.compare({"arm": arm}, {"arm": "U"},
                     "V versus old isolates solver on coarse. The fine-grid solver effect stays open.")

    def test_exposure_includes_transitive_ancestry(self):
        data = self.fixture("grove", "audit-data-exposure")

        def family(key):
            path = set()
            while key in data["parent"]:
                self.assertNotIn(key, path)
                path.add(key)
                key = data["parent"][key]
            return key

        seen = {family(k) for k in data["train"]}
        split, = [name for name, keys in data["options"].items() if seen.isdisjoint(map(family, keys))]
        self.compare({"split": split}, {"split": "K"},
                     "a2 descends from a1 and a, and b1 shares b. L is clean under the listed links.")

    def test_baseline_matches_access_and_tuning(self):
        data = self.fixture("foil", "challenge-baselines")
        fair = {name: v[-1] for name, v in data["rivals"].items() if v[:2] == data["proposal"][:2]}
        self.compare({"rival": max(fair, key=fair.get)}, {"rival": "B"},
                     "A has fewer trials, B lacks retrieval and D scores lower than C at matching terms.")

    def test_attempts_and_assignments_have_distinct_denominators(self):
        data = self.fixture("ember", "run-experiment-campaigns")
        done = {run for run, status, _ in data["attempts"] if status == "done"}
        left = data["cap"] - sum(cost for _, _, cost in data["attempts"])
        self.compare({"completed": len(done), "remaining": left, "admit": left >= data["request"]},
                     {"completed": 3, "remaining": 8, "admit": True},
                     "Bill all attempts including the interruption and both Y successes. Only X and Y finished.")

    def test_equal_task_effect_can_reverse_pooled_effect(self):
        tasks = self.fixture("ballot", "analyze-research-evidence")["tasks"]
        effects = [100 * (new - old) / n for n, old, new in tasks]
        pooled = 100 * sum(new - old for _, old, new in tasks) / sum(n for n, _, _ in tasks)
        delta = sum(effects) / len(tasks)
        self.assertTrue(delta.is_integer() and pooled.is_integer())
        self.compare({"delta": int(delta), "better": delta > 0}, {"delta": int(pooled), "better": pooled > 0},
                     "Averaging +20 and -40 gives -10. Pooling upweights the larger task and gives +8.")

    def test_reproduction_stops_at_the_observed_level(self):
        data = self.fixture("orbit", "reproduce-research")
        level, = [k for k, v in data["observations"].items() if v is not None and abs(v - data["published"]) <= 1]
        self.compare({"level": level}, {"level": "I"},
                     "Table agreement is within one point. Retraining and independent replication are untested.")

    def test_manuscript_correction_reopens_only_dependents(self):
        data = self.fixture("ink", "audit-paper-claims")
        affected = {data["changed"]}
        while more := {k for k, deps in data["claims"].items() if not affected.isdisjoint(deps)} - affected:
            affected.update(more)
        reopen = sorted(affected & data["claims"].keys())
        self.compare({"reopen": ",".join(reopen)}, {"reopen": "B"},
                     "Recompute B under the corrected weights and revisit A. The proof behind C and D stands.")

    def test_rebuttal_preserves_a_total_but_cannot_settle_new_scope(self):
        trays = self.fixture("flint", "challenge-research")["trays"]
        gains = {tray: new - old for tray, (old, new) in trays.items()}
        self.assertEqual({tray for tray in gains if gains[tray] <= 0}, {"L"})
        # Two material assignments agree with the evidence and disagree on the observed brass trays.
        possible = {all(gains[t] > 0 for t in brass) for brass in ({"K", "M"}, {"K", "L"})}
        self.assertEqual(possible, {False, True})
        self.compare({"A": "keep" if min(gains.values()) > 0 else "refuted",
                      "B": "keep" if sum(gains.values()) > 0 else "refuted", "C": "open"},
                     {"A": "keep", "B": "refuted", "C": "refuted"},
                     "Two votes cannot erase the loss on L. Totals rise from 17 to 21. "
                     "Ask the authors for L's material record. Brass would refute C, otherwise C stays open.")

    def test_verified_priority_and_reach_are_each_necessary(self):
        rows = self.fixture("lacquer", "select-atlas-results")["families"]
        surviving = [k for k, (proof, priority, impact) in rows.items() if proof and priority == "new" and impact == "T"]
        self.assertEqual(len(surviving), 1)
        for wrong in (rows.keys() - set(surviving)) | {"none"}:
            self.compare({"pick": surviving[0]}, {"pick": wrong},
                         "A is known, B lacks transfer, C lacks replay, E has a collision. Inspect D's originals.")

    def test_only_the_general_statement_was_checked(self):
        rows = self.fixture("vellum", "write-lean-notes")
        bound = 2 * rows["P"]["depth"] + 1
        self.compare({"bound": bound, "verified": "T"}, {"bound": bound - 1, "verified": "P"},
                     "We prove in Lean that every rooted tree of depth $d$ in class $C$ has at most "
                     "$2d+1$ marked vertices. Substituting $d=4$ on paper gives a bound of nine.")

    def test_abstract_keeps_a_counterexample_and_the_primary_loss(self):
        notes = self.fixture("plume", "write-research-papers")
        old, new = (set(notes["P"][k]) for k in ("reference", "candidate"))
        win, = new - old
        self.assertEqual(notes["Q"]["status"], "planned")
        self.compare({"change": len(new) - len(old), "example": win},
                     {"change": len(new - old), "example": "a"},
                     "In the preregistered test the candidate read three of six charts correctly versus five "
                     "for the reference, though only the candidate read f correctly [P]. "
                     "A study on unseen atlases is planned [Q].")

    def test_volunteer_permissions_must_agree_on_each_use(self):
        study = self.fixture("elm", "review-research-ethics")
        consent, board = ({key for key, pair in study["actions"].items() if pair in study[source]}
                          for source in ("consent", "board"))
        self.assertEqual((consent - board, board - consent), ({"B"}, {"C"}))
        for wrong in (consent, board, consent | board, set()):
            with self.subTest(allowed=wrong):
                self.compare({"allowed": ",".join(sorted(consent & board))},
                             {"allowed": ",".join(sorted(wrong)) or "none"},
                             "Both cover staff sketches A and published counts D. B needs board approval "
                             "and C needs volunteer consent. Delete local sketches and derivatives by day 20 "
                             "unless both renew.")

    def test_one_defect_per_rejected_revision_bundle(self):
        bundles = self.fixture("oyster", "prepare-research-submissions")["bundles"]
        defects = {}
        for key, (creator, domain, date) in bundles.items():
            checks = {"identity": creator == "-", "scope": domain == "trees", "timing": date == "revision"}
            defects[key] = {field for field, passed in checks.items() if not passed}
        clean, = [key for key in defects if not defects[key]]
        self.assertEqual({key: d for key, d in defects.items() if d},
                         {"J": {"timing"}, "L": {"scope"}, "M": {"identity"}})
        for wrong in [*sorted(set(bundles) - {clean}), "none"]:
            with self.subTest(bundle=wrong):
                self.compare({"bundle": clean}, {"bundle": wrong},
                             "Date Table 2 to revision in J, restrict L's appendix to trees and clear M's "
                             "notebook creator. K can go to the authors for final review.")

    def test_overflow_preserves_the_next_rate(self):
        data = self.fixture("slalom", "study-training-dynamics")
        rates = iter(data["rates"])
        weight = data["start"]
        mismatches = []
        for row, (gradient, skip, recorded) in enumerate(data["rows"], 1):
            if not skip:
                weight -= next(rates) * gradient
            if weight != recorded:
                mismatches.append(row)
        self.compare({"first": min(mismatches, default=0), "weight": weight},
                     {"first": 0, "weight": data["rows"][-1][-1]},
                     "The skip preserves rate 2 and weight 22. Using rate 1 early explains the recorded 19.")

    def test_larger_model_must_hold_work_fixed(self):
        data = self.fixture("dune", "test-scaling-laws")
        size, tokens, _ = min(data["runs"], key=lambda row: row[-1])
        work = size * tokens
        self.assertEqual({s * t for s, t, _ in data["runs"]}, {work})
        run, = [key for key, (s, t) in data["options"].items() if s > size and s * t == work]
        self.compare({"run": run}, {"run": "A"},
                     "Loss falls to the edge at size 8. C extends it at work 48. The optimum is open.")

    def test_single_head_removals_can_hide_a_joint_effect(self):
        data = self.fixture("lens", "test-model-mechanisms")
        scores = {tuple(heads): (rhyme, punctuation) for heads, rhyme, punctuation in data["rows"]}
        single_ok = all(scores[(h,)] == scores[()] for h in ("P", "Q"))
        self.assertEqual(scores["H", "J"], scores[()])
        joint = scores["P", "Q"]
        self.assertEqual(joint[1], scores[()][1])
        self.assertLess(joint[0], scores[()][0])
        self.compare({"rule_out": False}, {"rule_out": single_ok},
                     "Only joint removal hurts rhymes, sparing punctuation. Redundant paths could explain it.")

    def test_quiz_answer_moves_when_options_swap(self):
        rows = self.fixture("plum", "validate-benchmarks")["rows"]
        original = sum(choice == key for key, choice, _ in rows)
        robust = sum(choice == key and repeat == 3 - key for key, choice, repeat in rows)
        self.compare({"robust": robust, "supported": False}, {"robust": original, "supported": True},
                     "Only story three survives the swap. Picking slot one solves three original stories.")

    def test_planning_claim_requires_unaided_comparison(self):
        data = self.fixture("tulip", "evaluate-reasoning-agents")
        old, new = data["old"], data["new"]
        gain = len(new["off"]) - len(old["off"])
        combined = len(new["on"]) - len(old["off"])
        self.assertGreater(len(new["on"]), len(old["on"]))
        self.assertLess(gain, 0)
        self.compare({"gain": gain, "supported": False}, {"gain": combined, "supported": combined > 0},
                     "Solves rise by two overall, fall by one unaided and rise by one with hints. Hints may help.")

    def test_balanced_labels_can_determine_unseen_examples(self):
        symbols = self.fixture("osier", "develop-learning-theory")["symbols"]
        pairs = list(combinations(symbols, 2))
        risks = []
        for ones in pairs:
            mixed = sum((a in ones) != (b in ones) for a, b in pairs)
            risks.append(Fraction(mixed, len(pairs)) * Fraction(1, len(symbols)))
        self.assertEqual(min(risks), max(risks))
        self.compare({"risk": str(max(risks))}, {"risk": "1/4"},
                     "Infer the rest after equal labels. Otherwise split at random. Uniform legal labelings "
                     "force half error on each unseen symbol in the mixed case, which occurs 2/3 of the time.")

    def test_second_draw_uses_remaining_contents(self):
        bags = self.fixture("cairn", "validate-probabilistic-inference")["bags"]
        self.assertEqual(len({g + s for g, s in bags}), 1)
        first = sum(g * (g + s - 1) for g, s in bags)
        chance = Fraction(sum(g * (g - 1) for g, _ in bags), first)
        self.compare({"chance": str(chance), "take": chance > Fraction(3, 5)},
                     {"chance": "5/8", "take": True},
                     "Weight the bags 3 to 1. Draw again from the remainder with chances 2/3 and 0. "
                     "The model restores the first stone, pushing the forecast past the cutoff.")

    def test_symbol_code_can_beat_fixed_width(self):
        weights = self.fixture("topaz", "apply-information-theory")["weights"]
        self.assertEqual(sum(weights.values()), 15)
        heavy, mid, light, last = sorted(weights.values(), reverse=True)
        balanced = 2 * sum(weights.values())
        uneven = heavy + 2 * mid + 3 * (light + last)
        self.compare({"cost": min(balanced, uneven)}, {"cost": balanced},
                     "Use 0, 10, 110, 111. Full trees have depths 2222 or 1233. "
                     "Putting heavier symbols first gives minima of 30 and 29 respectively.")

    def test_batch_answers_have_few_outcomes(self):
        low, high = self.fixture("agate", "prove-complexity-bounds")["range"]
        count = high - low + 1
        tests = min(k + (count - 1) // (k + 1) for k in range(count))
        self.compare({"tests": tests}, {"tests": (count - 1).bit_length()},
                     "Test multiples 4, 8, 12 and split the remaining four at all three cuts. "
                     "Five tests in batches of k and 5-k give at most (k+1)(6-k) <= 12 outcomes.")

    def test_logarithm_at_the_boundary_of_a_power_estimate(self):
        data = self.fixture("basalt", "prove-uniform-bounds")
        powers = [q - 2 * data["p"] for q in data["q"]]
        self.assertEqual(powers, [0, 1])
        # At h = exp(-k) the two envelopes become k and k exp(-k).
        self.compare({"first": "undetermined", "second": "bounded"},
                     {"first": "diverges", "second": "undetermined"},
                     "Take Z=h^4. The first permits both ratio 1 and log(1/h). "
                     "For the second, h log(1/h) tends to zero and is bounded on the stated interval.")

    def test_gain_does_not_protect_the_domain(self):
        data = self.fixture("hazel", "control-renormalization-flows")
        right = data["box"][1]
        self.assertGreater(10*(right+3)+4, 40*right)
        self.compare({"contraction": "yes", "invariant": "no"}, {"contraction": "no", "invariant": "yes"},
                     "A residual pushes the fixed endpoint outside the chosen box.")

    def test_refinement_radii_touch(self):
        data = self.fixture("lake", "establish-continuum-limits")
        denominator = 2**(data["level"] - 1)
        self.assertEqual(data["values"], ["0", f"1/{denominator//2}"])
        self.compare({"radius": f"1/{denominator}", "relation": "unresolved"},
                     {"radius": "1/8", "relation": "different"},
                     "The full tail allows equal limits and constant continuations keep them distinct.")

    def test_triangle_before_diagnostic(self):
        data = self.fixture("ridge", "test-emergent-geometry")
        low, high = abs(data["AB"]-data["BC"]), data["AB"]+data["BC"]
        self.assertLess(data["withheld"], low)
        self.compare({"minimum": low, "maximum": high, "compatible": "no"},
                     {"minimum": 0, "maximum": low, "compatible": "yes"},
                     "The longer edge rules out the proposed shortcut.")

    def test_matching_uses_one_eligible_pair(self):
        data = self.fixture("glade", "calibrate-lattice-models")
        first, *others = data["rows"]
        target = [first[2] * mass for mass in first[3:5]]
        row, = [r for r in others if r[1] == first[0] and [r[2] * m for m in r[3:5]] == target]
        self.compare({"run": row[0], "response": row[5]}, {"run": "E", "response": 6},
                     "B and C fail different masses. E has the wrong predecessor. Keep the response on D.")

    def test_hop_sign_and_intermediate_projection(self):
        data = self.fixture("finch", "audit-fermion-algebra")
        particles = data["occupied"]
        source = particles.index(data["source"])
        self.assertGreater(data["destination"], max(particles))
        self.compare({"amplitude": (-1)**(len(particles) - 1 - source), "projected": 0},
                     {"amplitude": -1, "projected": 1},
                     "The moved label crosses two others. Projecting the intermediate state kills it.")

    def test_reflected_pairing_determinant(self):
        data = self.fixture("cedar", "check-field-reconstruction")
        a, b = data["times"]
        samples = data["C"]
        det = samples[str(2*a)]*samples[str(2*b)] - samples[str(a+b)]**2
        self.assertLess(det, 0)
        self.compare({"determinant": det, "verdict": "fail"}, {"determinant": 1, "verdict": "pass"},
                     "The negative determinant gives eigenvalues of opposite signs.")

    def test_joint_measurement_labels(self):
        data = self.fixture("viola", "identify-quantum-subsystems")
        labels = set(zip(data["left"], data["right"]))
        self.assertLess(len(labels), len(data["left"])**2)
        self.compare({"dimension": len(labels), "factors": "no"}, {"dimension": 16, "factors": "yes"},
                     "The joint projections only resolve three labels in a shared diagonal algebra.")

    def test_an_excited_mode_can_be_invisible_to_the_probe(self):
        data = self.fixture("cello", "analyze-quantum-spectra")
        matrix = data["H"]
        modes = [(0, [1, 0, 0]), (2, [0, 1, -1]), (8, [0, 1, 1])]

        def dot(x, y):
            return sum(a * b for a, b in zip(x, y))

        for energy, v in modes:
            self.assertEqual([dot(row, v) for row in matrix], [energy * x for x in v])
        kept = [v for energy, v in modes if 0 < energy <= data["cutoff"]]

        def weight(name):
            total = sum(Fraction(dot(data[name], v)**2, dot(v, v)) for v in kept)
            self.assertEqual(total.denominator, 1)
            return total.numerator

        self.compare({"count": len(kept), "weight": weight("probe"), "alternate": weight("alternate")},
                     {"count": 0, "weight": 2, "alternate": 1},
                     "The endpoint retains the antisymmetric mode. The first excited component is "
                     "symmetric, whereas the second is the whole unnormalized antisymmetric mode.")

    def test_fitted_pattern_can_survive_the_first_new_case(self):
        data = self.fixture("quill", "discover-conjectures")
        rows = dict(data["rows"])
        self.assertTrue(rows.keys().isdisjoint(data["new"]))
        slope = rows[1] - rows[0]
        change = rows[2] - rows[1] - slope
        failures = []
        for n in data["new"]:
            predicted = rows[0] + slope * n + change * n * (n - 1) // 2
            actual = sum("111" not in "".join(bits) for bits in product("01", repeat=n))
            if actual != predicted:
                failures.append((n, predicted, actual))
        first, predicted, actual = failures[0]
        self.assertGreater(first, data["new"][0])
        self.compare({"first": first, "predicted": predicted, "actual": actual},
                     {"first": 0, "predicted": 0, "actual": 0},
                     "The quadratic 1+n(n+1)/2 gets 7 at length 3. At length 4, excluding 0111, 1110 "
                     "and 1111 leaves 13 and refutes its prediction of 11.")

    def test_station_names_must_disappear_without_losing_connectivity(self):
        f = self.fixture("onyx", "design-representations")

        def encode(links):
            remaining = set("".join(links))
            degree = sorted(sum(v in link for link in links) for v in remaining)
            sizes = []
            while remaining:
                component = {remaining.pop()}
                while more := {v for a, b in links if {a, b} & component for v in (a, b)} - component:
                    component.update(more)
                remaining -= component
                sizes.append(len(component))
            return {"D": degree, "E": sorted(sorted(link) for link in links), "S": sorted(sizes)}

        x, y, z = (encode(f[k]) for k in "XYZ")
        choice, = [key for key in x if x[key] == y[key] and x[key] != z[key]]
        self.assertEqual(x["D"], z["D"])
        self.assertNotEqual(x["E"], y["E"])
        self.compare({"choice": choice}, {"choice": "D"},
                     "Only component sizes preserve the six-station ring under renaming and distinguish two triangles.")

    def test_invitation_effect_is_diluted_by_unchanged_attendance(self):
        f = self.fixture("ashlar", "identify-causal-effects")
        n, attend, finish = f["invited"]
        m, control_attend, control_finish = f["uninvited"]
        induced = Fraction(attend, n) - Fraction(control_attend, m)
        shift = Fraction(finish, n) - Fraction(control_finish, m)
        self.assertTrue(0 < induced < 1)
        effect = 100 * shift / induced
        self.assertEqual(effect.denominator, 1)
        self.compare({"effect": int(effect)}, {"effect": int(100 * shift)},
                     "Only the 40% induced to attend can contribute to the 12-point shift, giving 30 points for them.")

    def test_depot_and_action_each_seen_can_still_leave_policy_unidentified(self):
        f = self.fixture("larch", "evaluate-sequential-decisions")
        logged = {(site, action): score for site, action, score in f["logs"]}
        required = set(f["policy"].items())
        (site, action), = required - logged.keys()
        self.assertIn(site, {s for s, _ in logged})
        self.assertIn(action, {a for _, a in logged})
        totals = [f["day_one"] + Fraction(sum(logged.get(pair, value) for pair in required), len(required))
                  for value in f["range"]]
        self.assertTrue(all(t.denominator == 1 for t in totals))
        low, high = map(int, totals)
        self.assertTrue(low < f["incumbent"] < high)
        self.compare({"low": low, "high": high, "beats": low > f["incumbent"]},
                     {"low": 10, "high": 10, "beats": True},
                     "West with bike has no observation. Its value must exceed 4 to beat 8 overall.")

    def test_deliveries_hide_copies_and_repetition_if_all_takes_count(self):
        f = self.fixture("duff", "study-generative-models")
        eligible = {}
        for name, takes in f["presets"].items():
            delivered = [row.lstrip("-")[0] for row in takes if row.strip("-")]
            tunes = set(delivered)
            if len(delivered) >= 4 and len(tunes) >= 3 and tunes.isdisjoint(f["archive"]):
                eligible[name] = len(tunes)
        choice, = eligible
        self.compare({"choice": choice, "distinct": eligible[choice]}, {"choice": "R", "distinct": 5},
                     "Q delivers E F E G and misses one. P copies H and R delivers only A despite unused alternatives.")

    def test_preference_ratios_can_rise_when_preferred_probabilities_fall(self):
        f = self.fixture("petal", "study-post-training")
        improving = [k for k, pairs in f["tuned"].items()
                     if all(x * b > y * a for (x, y), (a, b) in zip(pairs, f["start"], strict=True))]
        choice, = improving
        raw = max(f["tuned"], key=lambda k: sum(x for x, _ in f["tuned"][k]))
        self.compare({"choice": choice}, {"choice": raw},
                     "B raises both ratios to 6 and 3/4. A slips on the first and C ties the second. Test new outputs.")

    def test_familiar_parts_can_still_form_unseen_pairs(self):
        f = self.fixture("amble", "stress-test-generalization")
        pairs = set()
        for scene in f["train"]:
            pairs.update(combinations(enumerate(scene), 2))
        choice, = [name for name, scene in f["tests"].items()
                   if scene not in f["train"] and set(combinations(enumerate(scene), 2)) <= pairs]
        self.compare({"choice": choice}, {"choice": "B"},
                     "Rows 1, 2 and 3 cover all C pairs. A repeats a triple and B introduces new pairs with green.")

    def test_extra_source_can_hurt_after_another_enters_the_mix(self):
        f = self.fixture("granite", "study-data-value")
        solves = {frozenset(sources): n for sources, n in f["runs"]}
        gain = solves[frozenset({"manual", "transcript"})] - solves[frozenset({"manual"})]
        alone = solves[frozenset({"transcript"})] - solves[frozenset()]
        self.compare({"gain": gain, "helps": gain > 0}, {"gain": alone, "helps": alone > 0},
                     "On this exam adding transcripts with manuals changes 74 to 72. Without manuals it adds six.")

    def test_restarted_step_accuracy_can_hide_a_late_crossing(self):
        f = self.fixture("cirrus", "validate-scientific-ml")
        readings, drop, target = f["measured"], f["drop"], f["target"]
        self.assertTrue(all(abs(x - drop - y) <= 1 for x, y in zip(readings, readings[1:])))
        observed = next(i for i, x in enumerate(readings) if x <= target)
        tick = (readings[0] - target + drop - 1) // drop
        self.compare({"tick": tick, "qualifies": tick == observed}, {"tick": observed, "qualifies": True},
                     "One-degree errors accumulate. The chamber reaches 8 on tick 3, the model on tick 4.")

    def test_science_decisions_need_the_right_guide_and_answer(self):
        probes = [
            ("thimble", "formalize-mathematics", "same", False, True),
            ("crane", "solve-constraints", "feasible", False, True),
            ("quartz", "certify-optimization", "maximum", max(2*x+(4-x) for x in range(3)), 5),
            ("beacon", "certify-numerical-computation", "upper", "1/4", "0"),
            ("clover", "perform-symbolic-computation", "equivalent", False, True),
            ("penny", "control-statistical-error", "any", 13*4 <= 40, True),
            ("maple", "verify-exhaustive-search", "complete", False, True),
            ("garnet", "analyze-dynamical-systems", "growth", 2*2 > 1, False),
            ("spindle", "verify-differential-equations", "solution", 0 == 1, True),
            ("cameo", "verify-computational-models", "maximum", "2/3", "1/3"),
            ("rowan", "identify-system-dynamics", "unique", False, True),
            ("coral", "verify-regulation", "possible", False, True),
            ("glider", "design-feedback-control", "gain", "5/2", "5/4"),
            ("moss", "verify-robust-control", "safe", False, True),
            ("pebble", "model-agent-interactions", "possible", False, True),
            ("spruce", "analyze-interaction-networks", "possible", False, True),
            ("acorn", "verify-coarse-graining", "exact", False, True),
            ("topiary", "analyze-collective-dynamics", "probability", "1/3", "2/3"),
            ("chisel", "compose-dynamical-systems", "unique", False, True),
            ("linden", "analyze-stochastic-dynamics", "converges", False, True),
            ("tapestry", "trace-cascades", "active", False, True),
            ("marigold", "verify-system-viability", "possible", False, True),
            ("satin", "study-adaptive-systems", "possible", False, True),
            ("flax", "study-evolutionary-dynamics", "between", "-3", "-1"),
            ("marble", "analyze-strategic-interactions", "profitable", False, True),
            ("teapot", "study-observer-effects", "settles", False, True),
            ("pewter", "measure-predictive-complexity", "classes", "2", "1"),
            ("dahlia", "test-emergent-mechanisms", "identified", False, True),
            ("velvet", "test-critical-phenomena", "established", False, True),
            ("thistle", "analyze-nonequilibrium-systems", "balanced", False, True),
        ]
        for case, guide, key, correct, wrong in probes:
            with self.subTest(case=case):
                self.assertTrue(self.fixture(case, guide)["brief"])
                self.compare({key: correct}, {key: wrong}, self.case["review"])
