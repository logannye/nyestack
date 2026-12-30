"""Read back each intake disposition and challenge its identity and evidence boundary."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"))
import intake_opportunities as opportunities
from engine_io import key
from intake_records import Index
from proof_catalog import Library


class OpportunityInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = Library()
        cls.index = Index(cls.lib)
        cls.data = opportunities.validate(cls.lib, cls.index)
        cls.lib.recheck()

    def test_complete_populations(self):
        summary = opportunities.query(self.data)
        self.assertEqual(set(summary["pilots"]), set(
            "branching risk sufficiency stopped-information controlled-motion oscillator-completeness "
            "neural-reward reverse-mode implementation".split()))
        self.assertEqual(set(summary["opportunities"]), set(
            "decision-risk polynomial-certificates tree-persistence quantum-recovery branching inverse-entropy "
            "path-laws sequential binomial weak-evolution ergodic proof-provenance roundoff linear-certificates "
            "quartets pinned-library literature-index".split()))
        topics = self.data["opportunities"]
        targets = sorted((name, sorted(row["questions"])) for name, row in topics.items())
        self.assertEqual(key(targets), "bf67ae20bedcf138b39c85555998687826fdb615a5b28a04e10090dd48c792be")
        pilots = sorted((name, [row["model_question"]] if "model_question" in row else sorted(row["questions"]))
                        for name, row in self.data["pilots"].items())
        self.assertEqual(key(pilots), "359ea6051adc1e8a837425d1bae56fe2f60c566f6542ec0625d39a36edd74843")
        self.assertEqual(summary["receipt"], self.index.receipt)
        self.assertEqual(summary["lock"], self.lib.table("intake/receipts.json")["lock"])
        self.assertEqual(len(summary["versions"]), 38)
        pairs = []
        original = []
        for name in summary["versions"]:
            row = opportunities.query(self.data, name)["versions"][name]
            prefix = f"https://github.com/{row['repo']}/blob/{row['commit']}/"
            self.assertTrue(row["urls"] and all(url.startswith(prefix) for url in row["urls"]))
            pairs.append((row["repo"], row["commit"]))
            if not name.startswith("hex") and name not in {"leancert", "packs", "quantum"}:
                original.append(pairs[-1])
        self.assertEqual(key(sorted(original)), "5cbe8c08e8df4596e9374223d0ff83c10eaa820af1474cbfd6e18ae51854f84d")
        self.assertEqual(key(sorted(pairs)), "513020a76d614395ca544b560238104ca04c61cc21f746cb27e38ebaa19f5f3c")
        for group in ("pilots", "opportunities"):
            for name in summary[group]:
                answer = opportunities.query(self.data, name)
                row = answer[group][name]
                self.assertTrue(row["target"] and row["limit"])
                for route in row["routes"]:
                    self.assertEqual(answer["proofs"][route], sorted(self.index.routes[route]["proofs"]))

    def test_upstream_comparison_precedes_port(self):
        rows = self.data["originals"]
        self.assertEqual({k: v["modules"] for k, v in rows.items()}, dict(
            ad=12, formalgen=2, neural=1179, polynomial=50, quantum=3, information=14, statlib=13))
        self.assertEqual(rows["formalgen"]["mode"], "compile and joint import")
        for family, record in rows.items():
            for source in record["sources"]:
                report = opportunities.query(self.data, source)
                self.assertEqual(report["originals"][family], record)
        broken = deepcopy(rows)
        broken["formalgen"]["inputs"] = rows["quantum"]["inputs"]
        with patch.object(self.lib, "table", return_value=broken), self.assertRaisesRegex(ValueError, "migrations.json"):
            opportunities.migrations(self.lib, self.data["versions"], self.index)
        policy = deepcopy(self.index.policy)
        policy["modules"]["Dyn"][1] = "8" * 64
        with patch.object(self.index, "policy", policy), self.assertRaisesRegex(ValueError, "migrations.json/formalgen"):
            opportunities.migrations(self.lib, self.data["versions"], self.index)

    def test_distinct_receivers_and_alternatives(self):
        branch = opportunities.query(self.data, "branching")
        self.assertIn("C41", branch["opportunities"]["branching"]["questions"])
        self.assertNotIn("C41", branch["pilots"]["branching"]["questions"])
        self.assertEqual(branch["proofs"]["trace-alternatives"],
                         ["NyeStack.Intake.EventCover.traces", "NyeStack.Intake.EventCover.wordsViaBranching"])
        oscillator = opportunities.query(self.data, "P25")
        self.assertNotIn("P25", self.index.questions)
        self.assertEqual(oscillator["pilots"]["oscillator-completeness"]["questions"], ["M50"])
        self.assertNotIn("pinned-library", oscillator["opportunities"])
        self.assertIn("pinned-library", opportunities.query(self.data, "M50")["opportunities"])
        self.assertEqual(opportunities.query(self.data, "answer-transport")["proofs"]["answer-transport"],
                         ["NyeStack.Intake.Requirement.transport"])

    def test_separate_models_never_supply_profile_proofs(self):
        for topic, model in (("neural-reward", "IntakeNeural"), ("implementation", "IntakeRelax")):
            answer = opportunities.query(self.data, model)
            self.assertEqual(answer["pilots"][topic]["state"], "separate-profile")
            self.assertNotIn(model, self.index.clients)
            self.assertEqual(answer, opportunities.query(self.data, topic))
            row = answer["pilots"][topic]
            policy = self.lib.table(f"intake/model-{row['profile']}.json")
            self.assertIn(row["model_target"], policy["proofs"])
            self.assertNotIn(row["model_target"], self.index.terms)
            self.assertEqual(answer, opportunities.query(self.data, row["model_target"]))
            self.assertEqual(answer, opportunities.query(self.data, policy["name"]))
        self.assertFalse(opportunities.query(self.data, "implementation")["proofs"])
        scalar = opportunities.query(self.data, "neural-reward")["proofs"]
        self.assertEqual(scalar["certified-reward"], ["NyeStack.Intake.ScalarQuery.discounted"])
        for name in ("tree-persistence", "inverse-entropy", "ergodic"):
            result = opportunities.query(self.data, name)
            self.assertFalse(result["pilots"])
            self.assertEqual(result["opportunities"][name]["state"], "follow-up")
            self.assertFalse(result["proofs"])

    def test_competing_pins(self):
        cslib = opportunities.query(self.data, "cslib")["versions"]["cslib"]
        self.assertEqual(cslib["other_versions"], ["cslib_prior", "cslib_tip"])
        for key in ("cslib_tip", "aeneas_tip", "physlib_tip"):
            answer = opportunities.query(self.data, key)
            self.assertFalse(answer["proofs"])
            self.assertEqual(answer["versions"][key]["role"], "comparison")
        rows = opportunities.query(self.data, "reverse-mode")["versions"]
        self.assertEqual(rows["numleanad"]["extra_pins"]["NumLean"], rows["numlean_ad"]["commit"])
        self.assertEqual(rows["scilean"]["extra_pins"]["NumLean"], rows["numlean_science"]["commit"])
        self.assertNotEqual(rows["numlean_ad"]["commit"], rows["numlean_science"]["commit"])
        reward = opportunities.query(self.data, "neural-reward")["versions"]
        self.assertEqual(reward["torchlean"]["extra_pins"]["floatlib"], reward["floatlib"]["commit"])
        lp = opportunities.query(self.data, "linear-certificates")["versions"]
        self.assertIsNone(lp["lp_verify"]["mathlib"])
        self.assertEqual(lp["cvxlean"]["role"], "reference")
        rust = opportunities.query(self.data, "implementation")["versions"]["aeneas"]
        self.assertEqual(rust["extra_pins"]["Charon"], "bea3fcc27f625ee05ffe2a1acd1d761e8d2f32b9")

    def test_held_and_allowed_edits(self):
        original = self.lib.table
        for edit in ("lock", "receipt", "substitute", "promote", "pin", "graft", "extra", "reorder"):
            data = deepcopy(original("intake/opportunities.json"))
            if edit in ("lock", "receipt"):
                data[edit] = "0" * 64
            elif edit == "substitute":
                data["opportunities"]["binomial"] = data["opportunities"]["path-laws"]
            elif edit == "promote":
                data["pilots"]["implementation"]["state"] = "scoped"
            elif edit == "pin":
                data["versions"]["cvxlean"]["commit"] = "f" * 40
            elif edit == "graft":
                data["pilots"]["risk"]["routes"] = ["binary-decisions"]
            elif edit == "extra":
                data["approved"] = True
            else:
                data["versions"] = dict(reversed(data["versions"].items()))

            def read(name):
                return data if name == "intake/opportunities.json" else original(name)

            with self.subTest(edit=edit), patch.object(self.lib, "table", read):
                if edit == "reorder":
                    self.assertEqual(opportunities.validate(self.lib, self.index), self.data)
                else:
                    with self.assertRaisesRegex(ValueError, "opportunities.json.*NYE-INTAKE-01"):
                        opportunities.validate(self.lib, self.index)

    def test_changed_provider_route_and_proof(self):
        providers = deepcopy(self.index.policy["providers"])
        providers["nearcs"]["rev"] = providers["statlib"]["rev"]
        routes = deepcopy(self.index.routes)
        routes["branching"]["proofs"] = routes["trace-alternatives"]["proofs"]
        terms = dict(self.index.terms)
        del terms["NyeStack.Intake.Experiment.equivalentRisks"]
        for attr, value in (("policy", dict(self.index.policy, providers=providers)),
                            ("routes", routes), ("terms", terms)):
            with self.subTest(attr=attr), patch.object(self.index, attr, value):
                with self.assertRaisesRegex(ValueError, "opportunities.json.*NYE-INTAKE-01"):
                    opportunities.validate(self.lib, self.index)

    def test_changed_isolated_policy(self):
        original = self.lib.table
        for model, name in (("neural", "torchlean"), ("neural", "floatlib"), ("relax", "aeneas")):
            table = f"intake/model-{model}.json"
            data = deepcopy(original(table))
            data["providers"][name]["rev"] = "f" * 40

            def read(path):
                return data if path == table else original(path)

            with self.subTest(name=name), patch.object(self.lib, "table", read):
                with self.assertRaisesRegex(ValueError, "opportunities.json/versions/" + name):
                    opportunities.validate(self.lib, self.index)

    def test_answers_are_independent(self):
        answer = opportunities.query(self.data, "risk")
        changed = opportunities.query(self.data, "risk")
        changed["proofs"]["decision-risk"].clear()
        changed["pilots"]["risk"]["routes"].clear()
        changed["versions"]["pool"]["extra_pins"].clear()
        self.assertNotEqual(answer, changed)
        self.assertEqual(answer, opportunities.query(self.data, "risk"))

    def test_unknown_input_does_not_escape(self):
        for name in ("", "unlisted-input", "../unlisted-input", ["unlisted-input"]):
            with self.assertRaisesRegex(ValueError, "NYE-INTAKE-01") as error:
                opportunities.query(self.data, name)
            self.assertNotIn("unlisted-input", str(error.exception))


if __name__ == "__main__":
    unittest.main()
