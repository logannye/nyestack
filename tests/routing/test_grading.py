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
