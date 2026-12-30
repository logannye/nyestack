"""Independent acceptance checks for pinned applications, controls and the read-only public interface."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/engineering-mode"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
import intake
import intake_probe
import intake_records as records
import intake_replay as replay
from engine_io import encode, key, sha
from proof_catalog import Library
import proof_optional


def raw(name):
    return json.loads((SKILL / "references" / name).read_bytes())


def call(*args, reject=None, program="intake.py"):
    result = subprocess.run([sys.executable, "-IB", SCRIPTS / program, *args],
                            cwd=ROOT, capture_output=True, timeout=45)
    if reject:
        if result.returncode != 2 or result.stdout or reject.encode() not in result.stderr:
            raise AssertionError((args, result.returncode, result.stderr))
        return
    if result.returncode or result.stderr:
        raise AssertionError((args, result.returncode, result.stderr))
    reply = json.loads(result.stdout)
    if reply["authority"] != "none":
        raise AssertionError("Lookup may not authorize a project action")
    return reply


class IntakeSources(unittest.TestCase):
    def test_ids_remain_exact(self):
        questions = raw("research-questions.json")["questions"]
        expected = {i for i, q in questions.items() if q["scope"] == "Theory or specification"}
        self.assertEqual(len(expected), 165)
        catalog = raw("intake/catalog.json")
        self.assertEqual(set(catalog), expected)
        intake_probe.validate_catalog(catalog, expected)
        for edit in ("missing", "bad_line", "module"):
            mutated = deepcopy(catalog)
            if edit == "missing":
                del mutated["M17"]
            if edit == "bad_line":
                mutated["M17"][2] = True
            if edit == "module":
                mutated["M17"][0] = "Mathlib...Hidden"
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, "NYE-INTAKE-03"):
                intake_probe.validate_catalog(mutated, expected)

    def test_closed_suppliers(self):
        policy = raw("intake/sources.json")
        records.validate_sources(policy)
        self.assertEqual(set(policy["providers"]), {
            "pfr", "quantum", "statlib", "nearcs", "leancert", "packs", "pool", "physlib", "formalgen",
            "numlean", "numleanad", "sos", "hexarith", "hexbasic", "hexmodarith", "hexmvpoly", "hexpoly"
        })
        self.assertFalse(policy["providers"]["packs"]["roots"])
        self.assertIn("Statlib.Testing.Sequential.KLDiv", policy["providers"]["statlib"]["roots"])
        for edit in ("hole", "orphan", "cycle", "license", "port"):
            changed = deepcopy(policy)
            target = changed["providers"]["nearcs"]["roots"][0]
            if edit == "hole":
                changed["modules"].pop(target)
            if edit == "orphan":
                changed["modules"]["Cslib.Orphan"] = ["nearcs", "f" * 64, []]
            if edit == "cycle":
                changed["modules"][target][2].append(target)
            if edit == "license":
                changed["providers"]["statlib"]["license_sha256"] = "unknown"
            if edit == "port":
                changed["ports"].clear()
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, "NYE-INTAKE-01"):
                records.validate_sources(changed)

    def test_fenced_sources(self):
        clients = raw("intake/clients.json")
        for name, row in clients.items():
            data = (SKILL / "references/intake" / (name + ".md")).read_bytes()
            body = records.client_text(name, row, data)
            self.assertEqual(row["sha256"], sha(body))
            self.assertNotIn(b"native_decide", body)
            self.assertNotIn(b"sorry", body)
            with self.assertRaisesRegex(ValueError, "NYE-INTAKE-01"):
                records.client_text(name, row, data.replace(b"lean\n", b"lean\n\n", 1))

    def test_large_statement_preserves_identity_and_rejects_bad_axiom(self):
        def observe(**kw):
            row = dict(name="Root", internal=False, kind="theorem", requires=["A", "B"], axioms=[],
                       signature="a" * (2 ** 20), body="", valueRefs=["B"])
            row.update(kw)
            frame, proofs = replay.compact(b'["Init"]\n' + encode(row), "Test")
            _, exports, _ = proof_optional.observation("Test", frame)
            self.assertEqual(proofs, {"Root": ["B"]})
            return exports
        self.assertNotEqual(observe(), observe(signature="a" * (2 ** 20) + "b"))
        with self.assertRaisesRegex(ValueError, "unsupported axiom"):
            observe(axioms=["hiddenAssumption"])
        with self.assertRaisesRegex(ValueError, "NYE-INTAKE-02"):
            observe(valueRefs=["Other"])

    def test_negative_controls_require_the_intended_failure(self):
        source = raw("intake/rejections.json")["Risk"]
        self.assertEqual(len(source.splitlines()), 8)
        correct = b"RejectRisk.lean:8:2: error: Type mismatch"
        self.assertEqual(replay.rejection("RejectRisk.lean", source, 1, correct)["diagnostic"], sha(correct))
        for result, text in ((0, correct), (1, correct.replace(b":8:", b":6:")),
                             (1, correct + b"\n" + correct), (1, b"RejectRisk.lean:8:2: error: unknown name")):
            with self.assertRaisesRegex(ValueError, "NYE-INTAKE-02"):
                replay.rejection("RejectRisk.lean", source, result, text)

    def test_object_inventory_is_separate_from_portable_results(self):
        inventory = dict(lock="a" * 64, members=5, objects="b" * 64)
        replay.check_objects(inventory, key(inventory))
        for field, drift in (("objects", "c" * 64), ("lock", "d" * 64), ("members", 6)):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "objects: NYE-INTAKE-02"):
                replay.check_objects(dict(inventory, **{field: drift}), key(inventory))

    def test_compact_terms_have_bounded_backward_references(self):
        tree = ["Eq", *([["sample", 0, "$0", "repeated value"]] * 700)]
        folded = records.compact(tree)
        self.assertEqual(len(folded["nodes"]), 2)
        self.assertEqual(tree, records.expand(folded, "example", 65536))
        for invalid in ([[-1]], [[-2], ["x"]], [[]], [["x"]] + [[-i, -i] for i in range(1, 40)]):
            with self.assertRaisesRegex(ValueError, "NYE-INTAKE-01"):
                records.expand({"nodes": invalid}, "example", 65536)

    def test_pinned_offline_boundary(self):
        call("replay", "--root", ".", "--lean", "/invalid", "--pin", "untrusted", "--trusted-local",
             "--objects-pin", "unknown", "--scratch", ".", program="intake_replay.py", reject="NYE-INTAKE-02")
        with self.assertRaisesRegex(ValueError, "NYE-INTAKE-02"):
            replay.lean_file("Cslib.../Other")


class PublicIntake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = Library()
        cls.index = records.Index(cls.lib)

    def test_source_notices(self):
        providers = {}
        for policy in ("sources", "model-relax", "model-neural"):
            providers.update(raw("intake/" + policy + ".json")["providers"])
        records.validate_notices(self.lib, providers)
        data = self.lib.asset(records.SOURCE_NOTICES)
        original = self.lib.asset
        nested = records.COINDUCTIVE
        with patch.object(self.lib, "asset", side_effect=lambda path:
                          original(path) + b"\n" if path == nested else original(path)), self.assertRaisesRegex(
                ValueError, "Coinductive-BSD-3-Clause.txt: NYE-INTAKE-01"):
            records.validate_notices(self.lib, providers)
        for owner, src, dst in (("torchlean", b"2026 TorchLean", b"2026 FloatLib"),
                                ("aeneas", b"~~~text aeneas ", b"~~~text "),
                                ("floatlib", b"~~~text floatlib", b"~~~text torchlean")):
            with self.subTest(owner=owner), patch.object(
                self.lib, "asset", side_effect=lambda name:
                    data.replace(src, dst) if name == records.SOURCE_NOTICES else original(name)
            ), self.assertRaisesRegex(ValueError, "source-notices.md/.*NYE-INTAKE-01"):
                records.validate_notices(self.lib, providers)

    def test_declarations_and_sources_have_different_status(self):
        status = call("check")
        self.assertEqual(status["questions"], 165)
        self.assertGreaterEqual(status["leads"], 120)
        self.assertEqual(status["external_modules"], 222)
        self.assertEqual(sum(v["compiled"] for v in status["providers"].values()), status["external_modules"])
        self.assertEqual(status["providers"]["packs"]["compiled"], 0)
        self.assertEqual(len(status["rejected"]), 20)
        self.assertEqual(status["clients"], len(raw("intake/clients.json")))
        m = call("show", "M55")
        self.assertEqual(m["source"]["symbol"], "Real.Gamma_add_one")
        self.assertEqual(m["status"], "source lead")
        self.assertEqual(m["question"], raw("research-questions.json")["questions"]["M55"]["question"])
        self.assertIn("long-exact", call("show", "M17")["related_applications"])
        call("show", "M000", reject="NYE-INTAKE-01")
        self.assertTrue(call("route", "recover-pair")["limit"])

    def test_receiving_module_can_be_recovered_in_dependency_order(self):
        law = "NyeStack.Intake.Diagonal.spectral_calculus"
        short = call("type", law, "--profile", "client")["signature"]
        full = call("type", law, "--profile", "client", "--expand")["signature"]
        self.assertEqual(short["term"], records.compact(full["term"]))
        self.assertEqual(full, self.index.terms[law])
        data = call("module", "IntakeSpectral", "--source")
        self.assertEqual(data["build_order"][-1]["module"], "IntakeSpectral")
        self.assertEqual(sha(data["source"].encode()), data["build_order"][-1]["sha256"])
        self.assertEqual(data["direct"], raw("intake/clients.json")["IntakeSpectral"]["imports"])
        staged = set()
        for item in data["build_order"]:
            name = item["module"]
            self.assertTrue(set(self.index.imports[name]) <= staged)
            self.assertNotIn(name, staged)
            staged.add(name)
        self.assertIn("IntakeQuantum", staged)
        self.assertNotIn("IntakePrograms", staged)
        self.assertTrue(any(r.get("port") for r in data["build_order"]))
        self.assertNotIn("source", call("module", "IntakeOrder"))
        call("module", "../other", "--source", reject="NYE-INTAKE-01")

    def test_signature_and_structure_filters(self):
        for profile, term, q in (("source", "Real.Gamma_add_one", "M55"),
                                 ("client", "NyeStack.Intake.conditioning", "M75"),
                                 ("core", "NyeStack.InvariantTransfer.transport", "C22"),
                                 ("optional", "NyeStack.Adjustment.absentArm", "M68")):
            with self.subTest(profile=profile):
                desc = call("type", term, "--profile", profile)
                self.assertIn(q, desc["related"])
                self.assertEqual(desc["signature"]["name"], term)
                structure = self.index.questions[q]["structures"][0]
                first = intake.proof_shapes.head(desc["signature"]["arguments"][0]["term"])
                hits = call("find", "--name", term, "--profile", profile, "--structure", structure,
                            "--binder", "0=" + first)
                self.assertIn(term, [h["name"] for h in hits["items"]])
        self.assertEqual(call("find", "--name", "NyeStack.Intake.conditioning", "--binder", "500=Fake")["count"], 0)
        call("find", "--name", "A", "--name", "B", reject="NYE-INPUT-001")
        call("find", "--binder=-2=Eq", reject="zero-based SLOT=HEAD")
        call("find", "--limit", "26", reject="NYE-INTAKE-01")

    def test_pages_and_cross_domain_results(self):
        a = call("find", "--profile", "source", "--limit", "2")
        b = call("find", "--profile", "source", "--limit", "2", "--offset", str(a["next_offset"]),
                 "--snapshot", a["snapshot"])
        self.assertEqual(a["snapshot"], b["snapshot"])
        self.assertTrue({x["name"] for x in a["items"]}.isdisjoint(x["name"] for x in b["items"]))
        call("find", "--profile", "client", "--offset", "2", "--snapshot", a["snapshot"], reject="NYE-INTAKE-01")
        call("find", "--offset", "1", reject="NYE-INTAKE-01")
        neighbors = call("related", "M75", "--cross-domain")
        self.assertTrue(neighbors["items"])
        self.assertTrue(all(not r["id"].startswith("M") and r["obligation"] for r in neighbors["items"]))

    def test_premises_and_alternatives(self):
        general = "NyeStack.Intake.recovered_eq"
        common = "InformationTheory.klDiv_comp_right_le"
        alt = "NyeStack.Intake.Diagonal.viaMeasure"

        def remove(*args):
            return {r["route"]: r for r in call("frontier", "--limit", "25", *args)["items"]}

        one = remove("--withdraw", general)
        self.assertEqual(one["recover-pair"]["remaining"], [alt])
        self.assertEqual(one["recover-pair"]["state"], "remaining")
        both = remove("--withdraw", common)
        self.assertEqual(both["recover-pair"]["state"], "held")
        self.assertFalse(both["recover-pair"]["remaining"])
        self.assertEqual(remove("--withdraw", common, "--withdraw", general, "--restore", common), one)
        log = remove("--withdraw", "NyeStack.Intake.logRewardEnclosure")
        self.assertTrue({"log-reward", "signed-rewards", "trajectory"} <= log.keys())
        self.assertNotIn("agreement", log)
        self.assertTrue(all(r["state"] == "held" for r in log.values()))
        trace = remove("--withdraw", "NyeStack.Intake.EventCover.traces")
        self.assertTrue({"compilation", "agreement", "orbit"} <= trace.keys())
        call("frontier", "--restore", common, reject="NYE-INTAKE-01")
        call("frontier", "--withdraw", "fictional", reject="NYE-INTAKE-01")

    def test_changed_pins_fail_before_discovery(self):
        original = self.lib.table
        for name in ("catalog", "receipts", "terms", "routes"):
            row = deepcopy(original("intake/" + name + ".json"))
            if name == "catalog":
                row["M55"][2] = 315
            if name == "receipts":
                row["modules"]["IntakeTraces"]["exports"]["NyeStack.Intake.Commit.agreement"]["axioms"].append("Bad")
            if name == "terms":
                row["Real.Gamma_add_one"]["conclusion"] = "True"
            if name == "routes":
                row["recover-pair"]["proofs"]["NyeStack.Intake.Diagonal.viaMeasure"]["requires"].append(
                    "NyeStack.Intake.recovered_eq")

            def change(path):
                return row if path == "intake/" + name + ".json" else original(path)

            with self.subTest(name=name), patch.object(self.lib, "table", change):
                with self.assertRaisesRegex(ValueError, "NYE-INTAKE-01"):
                    records.Index(self.lib)

    def test_alternatives_and_type_only_reference(self):
        routes = deepcopy(self.index.routes)
        r = routes["recover-pair"]
        r["proofs"]["NyeStack.Intake.EventCover.reached"] = dict(requires=["True"], excludes=[])
        with self.assertRaisesRegex(ValueError, "same elaborated statement"):
            records.check_routes(routes, self.index.questions, self.index.terms, self.index.exports, self.index.proofs)
        proofs = dict(self.index.proofs)
        proofs["NyeStack.Intake.Diagonal.viaOrder"] = []
        with self.assertRaisesRegex(ValueError, "proof term references"):
            records.check_routes(self.index.routes, self.index.questions, self.index.terms, self.index.exports, proofs)

    def test_cycles_and_lost_control(self):
        rows = {"r": dict(proofs={"q": {}}, questions=["M10"], challenges=["b"])}
        graph = {"q": ["y"], "y": ["q", "x"]}
        for cut in ("x", "b"):
            self.assertEqual(intake.changes(rows, graph, [cut])[0]["state"], "held")
        self.assertEqual(intake.changes(rows, graph, ["unrelated"]), [])


if __name__ == "__main__":
    unittest.main()
