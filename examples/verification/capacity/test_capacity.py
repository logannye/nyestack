"""Independently exercise receipt isolation, fair dispatch and accounting using tiny hand-calculable traces."""

from collections import deque
import json
from pathlib import Path
import unittest

from simulate import Candidate, Job, Run, offered_p95, replay

HERE = Path(__file__).resolve().parent


class CapacityControls(unittest.TestCase):

    def make(self, keys, optimized=True, slots=16):
        config = json.loads((HERE / "workload.json").read_text())
        config["worker_slots"] = slots
        obj = Run(config, config["scenarios"][0], optimized)
        obj.rows = [Candidate(i, key[0], 0, frozenset([key])) for i, key in enumerate(keys)]
        obj.arrivals = deque(obj.rows)
        return obj

    def test_exact_key_single_flight_and_candidate_binding(self):
        result = self.make([(0, "protocol", 7, 0)] * 2).total()
        self.assertEqual((result["coalesced"], result["retry_jobs"], result["timely"]), (1, 1, 2))
        self.assertEqual(result["service_by_kind"],
                         {"optimized_planning": 2, "protocol": 24, "candidate_binding": 4})
        self.assertEqual(result["offered_p95_seconds"], 27)

    def test_epoch_tenant_and_kind_are_distinct(self):
        keys = [(0,"analysis",0,0), (0,"analysis",0,1), (1,"analysis",0,0), (0,"protocol",0,0)]
        r = self.make(keys).total()
        self.assertEqual((r["cache_hits"], r["coalesced"]), (0, 0))
        self.assertEqual(r["service_by_kind"]["analysis"], 12)
        self.assertEqual(r["service_by_kind"]["protocol"], 12)

    def test_candidate_cannot_bind_incomplete_or_other_result(self):
        key = (0,"analysis",0,0)
        model = self.make([key], optimized=False)
        row = model.rows[0]
        with self.assertRaises(AssertionError):
            model.finish(Job("candidate_binding", 0, 0, [row]))
        with self.assertRaises(AssertionError):
            model.finish(Job("analysis", 0, (0,"analysis",0,1), [row]))

    def test_other_tenant_gets_service_during_a_burst(self):
        keys = [(0, "analysis", 0, 0)] * 1000 + [(1, "analysis", 0, 0)]
        model = self.make(keys, slots=2)
        r = model.total()
        self.assertEqual((r["admitted"], r["held"]), (33, 968))
        self.assertTrue(model.rows[-1].admitted)
        self.assertLessEqual(model.rows[-1].finished, 30)
        self.assertIsNone(r["offered_p95_seconds"])

    def test_percentile_includes_rejected_boundary(self):
        rows = [Candidate(i, 0, 0, frozenset(), finished=11) for i in range(20)]
        rows[0].finished = None
        self.assertEqual(offered_p95(rows), 11)
        rows[1].finished = None
        self.assertIsNone(offered_p95(rows))

    def test_saved_replay_matches(self):
        self.assertEqual(replay(), json.loads((HERE / "results.json").read_text()))


if __name__ == "__main__":
    unittest.main()
