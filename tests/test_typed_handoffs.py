"""Exercise a data dependency through actual protected plans, receipts and downstream observations."""

from pathlib import Path
from runpy import run_path
import unittest

KEY = {"subject_sha256": "a" * 64, "inputs_sha256": "b" * 64,
       "metric": "delay", "unit": "ms", "window": {"start": 10, "end": 20}}


def sample(high, low=0, unit="ms"):
    return {"unit": unit, "min": low, "max": high}


class TypedHandoffs(unittest.TestCase):
    def case(self, relation="equal", unit="ms", limit=20, **link):
        fixture = run_path(str(Path(__file__).with_name("test_composition.py")))
        fixture["RULES"].update(cache={"kind": "interval", **sample(40)},
                                worker={"kind": "interval", **sample(limit, unit=unit)})
        fixture["FACTS"].update(cache={"key": KEY, "interval": sample(20)}, worker={"from": "cache/joint"})
        case = fixture["CompositionTests"]()
        case.setUp()
        self.addCleanup(case.doCleanups)
        stages = {k: v["stages"]["merge"] for k, v in case.data["contracts"].items()}
        stages["cache"]["checks"]["joint"]["key"] = KEY
        stages["worker"]["requires"]["cache"] = {"key": KEY, "check": "joint", "source": "joint",
                                                "issuer": "cache-runner", "relation": relation, **link}
        return case, fixture

    def test_real_provider_and_copy_are_order_independent(self):
        case, fixture = self.case()
        case.prepare()
        original = case.verify()
        report = original["observations"]["worker/joint"]
        self.assertEqual((report["producer"], report["source"], report["issuer"]), ([0, 20], "cache/joint", "cache-runner"))
        import hashlib
        self.assertEqual(report["source_sha256"], hashlib.sha256((case.tmp / "cache").read_bytes()).hexdigest())
        for provider, copy, expected in ((20, 20, 0), (40, 40, 1), (40, 20, 1), (19, 20, 1), (20, None, 0)):
            with self.subTest(provider=provider, copy=copy):
                case.issue("cache", facts={"key": KEY, "interval": sample(provider)})
                facts = {"from": "cache/joint"}
                if copy is not None:
                    facts["copy"] = sample(copy)
                case.issue("worker", facts=facts)
                a = case.verify(expected)
                items = list(fixture["FACTS"].items())
                fixture["FACTS"].clear()
                fixture["FACTS"].update(reversed(items))
                b = case.verify(expected)
                self.assertEqual(a, b)
                if expected:
                    self.assertIn("worker/joint", str(a["problems"]))
                    self.assertEqual(a["observations"]["cache/joint"]["producer"], [0, provider])

    def test_wrong_key_source_issuer_reference_and_missing_evidence(self):
        case, _ = self.case()
        case.prepare()
        for key, change in (("subject_sha256", "c" * 64), ("inputs_sha256", "c" * 64), ("metric", "other"),
                            ("window", {"start": 11, "end": 20}), ("unit", "us")):
            case.issue("cache", facts={"key": {**KEY, key: change}, "interval": sample(20)})
            self.assertIn("remeasure", str(case.verify(1)["problems"]))
        case.issue("cache")
        self.assertIn("provider observation", str(case.verify(1, omit="cache")["problems"]))
        for facts in (sample(20), {"from": "other/joint"}, {"from": "cache/joint", "copy": None}):
            case.issue("worker", facts=facts)
            case.verify(1)
        for changes in (dict(issuer="other"), dict(source="absent"), dict(key={**KEY, "metric": "drift"}),
                        dict(relation="convert"), dict(unit="us")):
            bad, _ = self.case(**changes)
            bad.combine()
            bad.cli("plan", code=2)

    def test_checked_inclusion_and_exact_translation(self):
        case, _ = self.case("subset")
        case.prepare()
        case.issue("cache", facts={"key": KEY, "interval": sample(16, 4)})
        case.issue("worker", facts={"from": "cache/joint", "copy": sample(20, 1)})
        self.assertEqual(case.verify()["observations"]["worker/joint"]["producer"], [4, 16])
        case.issue("worker", facts={"from": "cache/joint", "copy": sample(15)})
        case.verify(1)
        case, _ = self.case("ms-to-us", "us", 20000)
        case.prepare()
        report = case.verify()["observations"]["worker/joint"]
        self.assertEqual((report["producer"], report["key"]), ([0, 20000], {**KEY, "unit": "us"}))
        case.issue("cache", facts={"key": KEY, "interval": sample(21)})
        case.verify(1)


if __name__ == "__main__":
    unittest.main()
