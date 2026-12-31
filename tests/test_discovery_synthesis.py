"""Exercise typed synthesis through its public boundary with independent finite oracles."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"))

import discovery_synthesis as synthesis
import discovery_index as index
from engine_io import key


def row(name, conclusion, *, context=(), premises=(), **extra):
    return dict(id=name, domain=name, context=list(context), premises=list(premises),
                conclusion=conclusion, **extra)


def request(fragments, receivers=(), **extra):
    return dict(schema="nyestack.discovery.synthesis/1", op="synthesize", bound=3, fragments=fragments,
                receivers=list(receivers), **extra)


def substitute(term, binding):
    if isinstance(term, list):
        return [substitute(x, binding) for x in term]
    return binding.get(term, term)


class Synthesis(unittest.TestCase):
    def test_exact_recovery_and_disconnected_receiver(self):
        data = synthesis.example()
        before = deepcopy(data)
        output = synthesis.run(data)
        self.assertEqual(data, before)
        self.assertFalse(output["grants_reuse"])
        self.assertEqual(output["proof_status"], "open")
        a, b, c = ("?v0", "?v1", "?v2")
        expected = dict(variables={a: "Nat", b: "Nat", c: "Nat"}, context=[],
                        premises=[["le", a, b], ["le", b, c]], conclusion=["le", a, c])
        self.assertEqual(output["candidate"], expected)
        self.assertEqual(output["route"]["needs"], expected["premises"])
        for obs, receipt in zip(data["fragments"], output["recovery"], strict=True):
            self.assertTrue(receipt["recovered"])
            self.assertEqual(obs["id"], receipt["id"])
            for field in ("context", "premises", "conclusion"):
                self.assertEqual(obs[field], substitute(expected[field], receipt["substitution"]))
        good, bad = output["receivers"]
        self.assertTrue(good["matches"])
        self.assertFalse(good["seen"])
        self.assertEqual(good["substitution"], {a: "2", b: "3", c: "4"})
        self.assertFalse(bad["matches"])
        self.assertEqual(bad["mismatch"], "premises[1][1].binding")
        self.assertIsNone(bad["substitution"])
        output["route"]["needs"][0][1] = "0"
        self.assertEqual(output["candidate"], expected)

    def test_exhaustive_order_counts_and_challenges(self):
        for n in (1, 2, 4, 7):
            with self.subTest(n=n):
                out = synthesis.run(dict(synthesis.example(), bound=n - 1))
                c = out["challenge"]
                self.assertEqual(c["assignments"], n ** 3)
                self.assertEqual(c["admissible"], n * (n + 1) * (n + 2) // 6)
                self.assertEqual(out["cost"]["assignments"], 3 * n ** 3)
                self.assertEqual(c["status"], "bounded-survivor")
                self.assertIsNone(c["counterexample"])
                self.assertEqual(len(out["weakenings"]), 2)
                for i, w in enumerate(out["weakenings"]):
                    self.assertEqual(w["index"], i)
                    self.assertEqual(w["challenge"]["admissible"], n * n * (n + 1) // 2)
                    witness = w["challenge"]["counterexample"]
                    if n == 1:
                        self.assertIsNone(witness)
                    else:
                        x, y, z = (witness[f"?v{j}"] for j in range(3))
                        self.assertGreater(x, z)
                        self.assertEqual((x <= y, y <= z), (i == 1, i == 0))

    def test_shifted_bound_and_no_accidental_column_merge(self):
        data = synthesis.balance_example()
        output = synthesis.run(data)
        names = [f"?v{i}" for i in range(5)]
        self.assertEqual(output["candidate"]["variables"], dict.fromkeys(names, "Nat"))
        for item, evidence in zip(data["fragments"], output["recovery"], strict=True):
            for field in ("context", "premises", "conclusion"):
                self.assertEqual(substitute(output["candidate"][field], evidence["substitution"]), item[field])
        self.assertEqual(output["receivers"][0]["substitution"], dict(zip(names, "34725")))
        self.assertEqual(output["route"]["needs"], output["candidate"]["context"] + output["candidate"]["premises"])
        self.assertEqual([w["scope"] for w in output["weakenings"]], ["context", "premises"])
        trials = [output["challenge"]] + [w["challenge"] for w in output["weakenings"]]
        for index, trial in enumerate(trials):
            satisfied, false = 0, []
            for code in range(4 ** 5):
                a, b, c, x, y = digits = [(code >> shift) % 4 for shift in (8, 6, 4, 2, 0)]
                if (index == 1 or a + b <= c) and (index == 2 or x <= y):
                    satisfied += 1
                    if a + x + b > c + y:
                        false.append(dict(zip(names, digits)))
            self.assertEqual(trial["assignments"], 1024)
            self.assertEqual(trial["admissible"], satisfied)
            self.assertEqual(trial["counterexample"], false[0] if false else None)

    def test_holdout_and_first_row_order_cannot_change_the_law(self):
        data = synthesis.balance_example()
        original = synthesis.run(data)
        data["receivers"] = [dict(deepcopy(data["fragments"][0]), id="copy", domain="hidden"),
                             row("other", ["lt", "0", "30"])]
        data["fragments"].reverse()
        for i, source in enumerate(data["fragments"]):
            source.update(id=str(i), domain="hidden")
        other = synthesis.run(data)
        for key in ("candidate", "candidate_id", "typed_id", "challenge", "weakenings", "definitions"):
            self.assertEqual(original[key], other[key])
        self.assertNotEqual(original["request_id"], other["request_id"])
        self.assertTrue(other["receivers"][0]["seen"])
        self.assertFalse(other["receivers"][1]["matches"])

    def test_false_boolean_law_despite_recovering_all_training_cases(self):
        def obs(i, a, b):
            return row(i, ["beq", ["band", a, b], a])

        data = request([obs("A", "false", "true"), obs("B", "true", "true"), obs("C", "false", "false")],
                       [obs("D", "true", "false")])
        out = synthesis.run(data)
        self.assertTrue(out["receivers"][0]["matches"])
        self.assertEqual(out["receivers"][0]["instance"]["status"], "counterexample")
        self.assertTrue(all(r["instance"]["status"] == "witness" for r in out["recovery"]))
        self.assertEqual(out["challenge"]["status"], "counterexample")
        self.assertEqual(out["challenge"]["counterexample"], {"?v0": True, "?v1": False})
        self.assertEqual(out["challenge"]["assignments"], 4)
        self.assertIsNone(out["route"])
        self.assertFalse(out["grants_reuse"])
        for item in data["fragments"]:
            x, y = item["conclusion"][1][1:]
            item["conclusion"][2] = ["band", y, x]
        valid = synthesis.run(data)
        self.assertEqual(valid["challenge"]["status"], "bounded-survivor")
        self.assertFalse(valid["receivers"][0]["matches"])

    def test_counterexample_outside_cutoff_stays_visible(self):
        data = request([row(str(i), ["lt", str(i), "4"]) for i in range(3)],
                       [row("over", ["lt", "4", "4"])])
        result = synthesis.run(data)
        self.assertEqual(result["challenge"]["status"], "bounded-survivor")
        self.assertEqual(result["receivers"][0]["instance"]["status"], "counterexample")
        self.assertEqual(result["receivers"][0]["substitution"], {"?v0": "4"})
        data["bound"] = 4
        self.assertEqual(synthesis.run(data)["challenge"]["counterexample"], {"?v0": 4})

    def test_hypotheses_vacuity_unused_binders_and_unbounded_intermediates(self):
        data = request([row(str(i), ["lt", "3", ["succ", "3"]], premises=[["lt", str(i), "0"]]) for i in (0, 1)])
        out = synthesis.run(data)
        self.assertEqual(out["challenge"]["status"], "vacuous")
        self.assertEqual(out["challenge"]["admissible"], 0)
        self.assertEqual(out["recovery"][0]["instance"]["status"], "assumption-failed")
        weak, = out["weakenings"]
        self.assertEqual(weak["candidate"]["variables"], {})
        self.assertEqual(weak["challenge"]["assignments"], 1)
        self.assertEqual(weak["challenge"]["witness"], {})
        self.assertIsNone(weak["challenge"]["counterexample"])

    def test_structural_transfer_over_uninterpreted_sort_and_typed_definition(self):
        sig = {"a": ["State"], "b": ["State"], "c": ["State"], "read": ["State", "Signal"],
               "fired": ["Signal", "Prop"], "stable": ["Signal", "Prop"]}

        def obs(tag, source, target):
            return row(tag, ["stable", ["read", target]], context=[["fired", ["read", source]]])

        data = request([obs("A", "a", "a"), obs("B", "b", "b")],
                       [obs("C", "c", "c"), obs("D", "a", "c")], signature=sig)
        out = synthesis.run(data)
        self.assertEqual(out["candidate"]["variables"], {"?v0": "State"})
        self.assertEqual([r["matches"] for r in out["receivers"]], [True, False])
        self.assertEqual(out["challenge"]["status"], "uninterpreted")
        self.assertEqual(out["challenge"]["assignments"], 0)
        self.assertEqual(out["challenge"]["unknown_sorts"], ["State"])
        self.assertEqual(out["definitions"], [dict(variables={"?v0": "State"}, body=["read", "?v0"],
                                                   sort="Signal", occurrences=["context[0][1]", "conclusion[1]"])])
        sig["read"][-1] = sig["fired"][0] = sig["stable"][0] = "Voltage"
        self.assertNotEqual(out["typed_id"], synthesis.run(data)["typed_id"])
        sig["read"][0] = "Voltage"
        with self.assertRaisesRegex(ValueError, r"fragments\[0\].context"):
            synthesis.run(data)

    def test_scope_and_simultaneous_recovery(self):
        def symbolic(tag, x, y):
            return row(tag, ["le", x, ["add", x, y]], variables={x: "Nat", y: "Nat"})

        data = request([symbolic("A", "?v1", "?v0"), row("B", ["le", "1", ["add", "1", "2"]])],
                       [symbolic("C", "?left", "?right")])
        out = synthesis.run(data)
        self.assertEqual(out["recovery"][0]["substitution"], {"?v0": "?v1", "?v1": "?v0"})
        self.assertTrue(out["receivers"][0]["seen"])
        self.assertEqual(out["receivers"][0]["substitution"], {"?v0": "?left", "?v1": "?right"})
        data["fragments"][1] = symbolic("D", "?other", "?name")
        with self.assertRaisesRegex(ValueError, "structurally different"):
            synthesis.run(data)

    def test_cluster_keeps_role_order_and_multiplicity(self):
        data = synthesis.example()
        data["fragments"].extend(synthesis.balance_example()["fragments"])
        data["fragments"].append(row("lone", ["eq", "0", "0"]))
        with self.assertRaisesRegex(ValueError, "cluster"):
            synthesis.run(data)
        out = synthesis.run(dict(data, op="cluster"))
        self.assertEqual([len(c["recovery"]) for c in out["cohorts"]], [2, 3])
        self.assertEqual(out["deferred"], ["lone"])
        other = synthesis.example()
        for obs in other["fragments"]:
            obs["premises"].append(obs["premises"][0])
        repeated = synthesis.run(other)
        self.assertEqual(len(repeated["route"]["needs"]), 3)
        self.assertEqual(len(repeated["weakenings"]), 3)
        self.assertFalse(repeated["receivers"][0]["matches"])
        self.assertEqual(repeated["weakenings"][0]["challenge"]["status"], "bounded-survivor")

    def test_ground_receiver_resumes_as_one_joint_index_question(self):
        proposed = synthesis.run(synthesis.example())
        data = index.example()
        data["signature"] = proposed["signature"]
        fact, question = data["records"]
        for record in data["records"]:
            record["pins"]["language"] = key(proposed["signature"])
            record["pins"]["context"] = key(proposed["candidate"]["context"])
        route = proposed["route"]
        route["bindings"] = {"?v0": "2", "?v2": "4"}
        question["routes"] = [route]
        fact["claim"] = ["le", "2", "3"]
        partial, = index.run(data)["backward"]["q"]
        self.assertEqual(partial["residual"], [["le", "3", "4"]])
        data["records"].append(dict(fact, id="wrong", claim=["le", "4", "3"]))
        self.assertEqual(index.run(data)["status"]["q"], "pending")
        data["records"].append(dict(fact, id="right", claim=["le", "3", "4"]))
        resumed = index.run(data)
        complete, = [r for r in resumed["backward"]["q"] if not r["residual"]]
        self.assertEqual(complete["bindings"], proposed["receivers"][0]["substitution"])
        self.assertFalse(resumed["grants_reuse"])

    def test_invalid_requests_fail_closed(self):
        valid = synthesis.example()
        for field, value in [("extra", True), ("schema", None), ("op", {}), ("bound", False),
                             ("bound", -1), ("bound", 256), ("bound", 255), ("fragments", []),
                             ("receivers", 0), ("signature", {"le": ["Nat"]}), ("signature", []),
                             ("signature", {"03": ["Nat"]}), ("signature", {"5": ["Bool"]})]:
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "Retry"):
                synthesis.run(dict(valid, **{field: value}))
        for field, value in [("id", "d1"), ("domain", None), ("variables", {"?x": "Nat"}),
                             ("premises", {}), ("context", [False]), ("context", ["true"]),
                             ("conclusion", ["le", "0", "true"]), ("conclusion", ["le", "1", "?missing"]),
                             ("conclusion", ["?head", "1"]), ("conclusion", ["le", "1"]),
                             ("conclusion", ["le", "007", "2"]), ("conclusion", ["le", "2", "1000000000"]),
                             ("conclusion", ["__import__", "os"]), ("conclusion", [[], "0"])]:
            data = synthesis.example()
            data["receivers"][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, r"receivers\[0\]"):
                synthesis.run(data)


if __name__ == "__main__":
    unittest.main()
