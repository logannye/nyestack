"""Control the routing grader without installing a client or making a model request."""

import tempfile
import unittest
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
