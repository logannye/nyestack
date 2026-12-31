"""Recognition, scope, witness fidelity and finite predictions for procedure synthesis."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

import discovery_procedure as procedure  # noqa: E402
import discovery_search as search  # noqa: E402
import discovery_synthesis as synthesis  # noqa: E402
from engine_io import key, sha  # noqa: E402


def strict():
    q = procedure.example()
    for row in q["problem"]["fragments"] + q["problem"]["receivers"]:
        for edge in [*row["premises"], row["conclusion"]]:
            edge[0] = "lt"
    return q


class ProcedureTests(unittest.TestCase):
    def test_recompute_provenance_and_keep_open(self):
        request = procedure.example()
        before = deepcopy(request)
        r = procedure.run(request)
        self.assertEqual(request, before)
        self.assertEqual(r["synthesis"], key(synthesis.run(request["problem"])))
        self.assertEqual(r["request_id"], key(r["request"]))
        self.assertEqual(r["source"], key(request))
        self.assertEqual(r["proof_status"], "open")
        self.assertFalse(r["grants_reuse"])
        q = r["request"]
        self.assertEqual(q["imports"], ["DiscoveryChain"])
        self.assertEqual(len(q["providers"]), 1)
        self.assertEqual(r["implementation"], sha(q["providers"][0]["source"].encode()))
        self.assertEqual(q["profile"], "bundled")
        self.assertIn("expected actual : List Nat", q["target"])
        self.assertIn("actual = expected ∧", q["target"])
        self.assertIn("Nat.le_trans", q["requires"])
        self.assertIn("NyeStack.DiscoveryChain.sound", q["requires"])
        self.assertEqual(q["receiver"], r["table"][2]["receiver"])
        self.assertNotEqual(len(r["table"][0]["expected"]), len(r["table"][2]["expected"]))
        self.assertNotIn("nyAnswer", q["receiver"]["target"])
        self.assertIn("[5, 7] [7]", q["receiver"]["reject"])

    def test_finite_oracle_and_receivers(self):
        for request in (procedure.example(), strict()):
            r = procedure.run(request)
            for row in r["table"]:
                with self.subTest(relation=r["relation"], case=row["id"]):
                    path = [row["x"], *row["expected"], row["y"]]
                    verdict = row["actual"] == row["expected"] and sorted(path) == path
                    if r["relation"] == "lt" and len(set(path)) < len(path):
                        verdict = False
                    self.assertIs(row["output"], verdict)
                    self.assertIn(row["call"], row["receiver"]["target"])
                    self.assertIn("nyAnswer", row["receiver"]["term"])
                    self.assertNotEqual(row["receiver"]["target"], row["receiver"]["reject"])
                    search.validate(dict(r["request"], receiver=row["receiver"]))
            self.assertEqual([row["output"] for row in r["table"]],
                             [True, True, True, False, False, False, r["relation"] == "le", True])

    def test_provenance_aliases_do_not_become_code(self):
        q = procedure.example()
        q["problem"]["fragments"][0].update(id="run_tac arbitrary", domain="import Other")
        q["problem"]["receivers"][0]["id"] = q["receiver"] = "admit"
        out = procedure.run(q)
        self.assertNotIn("run_tac arbitrary", str(out))
        self.assertNotIn("import Other", str(out))
        self.assertNotIn("admit", str(out))
        q["problem"]["receivers"][0]["premises"][0][1] = "1) := by admit"
        with self.assertRaises(ValueError):
            procedure.run(q)

    def test_unsupported_inputs_never_supply_their_own_law(self):
        for edit in (lambda q: q.update(candidate={"proof": True}),
                     lambda q: q.update(receiver="unknown"),
                     lambda q: q.update(schema="other"),
                     lambda q: q["problem"].update(op="cluster"),
                     lambda q: q["problem"]["fragments"][0].update(variables={"?x": "Nat"}),
                     lambda q: q["problem"]["receivers"][0].update(domain="distance"),
                     lambda q: q["problem"]["receivers"][0].update(context=[["lt", "4", "4"]]),
                     lambda q: q["problem"]["receivers"][0].update(conclusion=["lt", "4", "9"]),
                     lambda q: q["problem"]["receivers"][0].update(conclusion=["le", "4", "10"]),
                     lambda q: q["problem"]["receivers"][0].update(premises=[["le", "4", "9"]]),
                     lambda q: q["problem"]["receivers"][0].update(premises=[["le", "4", "6"], ["le", "6", "9"]])):
            q = procedure.example()
            edit(q)
            with self.assertRaises(ValueError):
                procedure.run(q)
        with patch.object(procedure.Path, "read_bytes", return_value=b"changed source"):
            with self.assertRaisesRegex(ValueError, "implementation"):
                procedure.run(procedure.example())

    def test_endpoints_alone_and_wrong_intermediate_cannot_authorize(self):
        q = procedure.example()
        # The requested inequalities and each supplied comparison are all true.
        # The second arguments are disconnected at one shared occurrence.
        for row in q["problem"]["fragments"]:
            row["premises"][1][1] = row["conclusion"][2]
        result = synthesis.run(q["problem"])
        self.assertTrue(all(r["instance"]["status"] == "witness" for r in result["recovery"]))
        with self.assertRaisesRegex(ValueError, "intermediate witness"):
            procedure.run(q)
        q = procedure.example()
        q["problem"]["receivers"][0]["premises"][1][1] = "6"
        with self.assertRaisesRegex(ValueError, "intermediate witness"):
            procedure.run(q)

    def test_source_and_receiver_context_are_preserved_or_refused(self):
        q = procedure.example()
        for row in q["problem"]["fragments"]:
            row["context"] = [["le", "0", "2"], ["lt", "3", "4"]]
        out = procedure.run(q)
        for i in (0, 1):
            source = out["table"][i]
            self.assertEqual(source["source"], key(q["problem"]["fragments"][i]))
            self.assertEqual(source["context"], ["((0 : Nat) ≤ 2)", "((3 : Nat) < 4)"])
            for field in ("target", "term", "reject"):
                self.assertIn("((0 : Nat) ≤ 2) ∧ (((3 : Nat) < 4)", source["receiver"][field])
        self.assertIn("((1 : Nat) < 4)", out["request"]["receiver"]["target"])
        q["problem"]["fragments"][1]["context"][0] = ["le", "5", "4"]
        with self.assertRaisesRegex(ValueError, "ground instance"):
            procedure.run(q)

    def test_longer_independent_receiver_and_synthetic_atomic_refusal(self):
        q = strict()
        recipient = q["problem"]["receivers"][0]
        recipient["premises"] = [["lt", str(i), str(i + 1)] for i in range(4, 12)]
        recipient["conclusion"] = ["lt", "4", "12"]
        result = procedure.run(q)
        self.assertEqual(result["table"][2]["actual"], list(range(5, 12)))
        self.assertIn("Nat.lt_trans", result["request"]["requires"])
        for i, row in enumerate(q["problem"]["fragments"]):
            row["premises"] = [["le", str(i), str(i)]] * 2
            row["conclusion"] = ["le", str(i), str(i)]
        with self.assertRaisesRegex(ValueError, "intermediate role"):
            procedure.run(q)


if __name__ == "__main__":
    unittest.main()
