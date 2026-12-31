"""Check source statements and their concrete consumers before cold Lean replay."""

from copy import deepcopy
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"))

import discovery_render as render
import discovery_search as search
from engine_io import key


def problem(make):
    request = render.example()
    rows = [dict(id=name, domain=name, context=[], premises=[]) for name in ("a", "b", "p1")]
    for i, row in enumerate(rows):
        row.update(make(i))
    request["problem"].update(fragments=rows[:2], receivers=rows[2:])
    return request


class Render(unittest.TestCase):
    def test_equivalent_constructor_spellings_are_not_a_new_use(self):
        pairs = [(["lt", "2", "1"], ["eq", "0", "1"]),
                 (["beq", "false", "true"], ["isTrue", "false"]),
                 (["isTrue", "false"], ["beq", "false", "true"])]

        def build(i):
            left, right = pairs[i]
            return dict(context=[["implies", left, right]], premises=[["not", right]],
                        conclusion=["not", left])

        with self.assertRaisesRegex(ValueError, "distinct rendered Lean"):
            render.run(problem(build))
        pairs.reverse()
        with self.assertRaisesRegex(ValueError, "distinct rendered Lean"):
            render.run(problem(build))

    def test_bundled_question_and_recovered_closed_uses(self):
        data = render.example()
        saved = deepcopy(data)
        out = render.run(data)
        self.assertEqual(saved, data)
        self.assertEqual(out["source"], key(data["problem"]))
        self.assertFalse(out["grants_reuse"])
        self.assertEqual(out["proof_status"], "open")
        self.assertEqual(out["claim"], "∀ (v0 : Nat) (v1 : Nat) (v2 : Nat), (v0 ≤ v1) → (v1 ≤ v2) → (v0 ≤ v2)")
        candidate = out["request"]
        self.assertEqual(candidate["target"],
                         "(v0 : Nat) (v1 : Nat) (v2 : Nat) (h0 : (v0 ≤ v1)) (h1 : (v1 ≤ v2)) : (v0 ≤ v2)")
        receiver = candidate["receiver"]
        self.assertNotIn("→", receiver["target"])
        self.assertEqual(receiver["target"],
                         ": (((2 : Nat) ≤ (4 : Nat)) ∧ (((0 : Nat) ≤ (2 : Nat)) ∧ ((1 : Nat) ≤ (3 : Nat))))")
        self.assertEqual(receiver["term"].count("nyAnswer"), 3)
        self.assertEqual(receiver["term"].count("by decide"), 6)
        self.assertEqual(receiver["reject"], ": False")
        self.assertEqual(out["receiver"]["source"], key(data["problem"]["receivers"][0]))
        for i, recovery in enumerate(out["recovery"]):
            self.assertEqual(recovery["source"], key(data["problem"]["fragments"][i]))
            self.assertIn(recovery["application"], receiver["term"])
        for q in [candidate, *(r["request"] for r in out["refutations"])]:
            self.assertEqual(q, search.validate(q))
            self.assertEqual(q["profile"], "bundled")
            for field in ("imports", "providers", "rules", "requires", "witnesses", "resume"):
                self.assertEqual(q[field], [])

    def test_counterexamples_reject_both_missing_links(self):
        refs = render.run(render.example())["refutations"]
        self.assertEqual([(r["scope"], r["index"]) for r in refs], [("premises", 0), ("premises", 1)])
        for i, entry in enumerate(refs):
            v = entry["assignment"]
            x, y, z = (v[f"?v{j}"] for j in range(3))
            self.assertGreater(x, z)
            self.assertEqual((x <= y, y <= z), (i == 1, i == 0))
            assumption = ("(v1 ≤ v2)", "(v0 ≤ v1)")[i]
            self.assertTrue(entry["claim"].endswith(f"{assumption} → (v0 ≤ v2)"))
            question = entry["request"]
            self.assertIn("∧ (¬", question["target"])
            self.assertIn(f"(¬ ({entry['claim']}))", question["receiver"]["target"])
            self.assertIn(f"nyAnswer.2 (alleged ({x} : Nat) ({y} : Nat) ({z} : Nat) nyAnswer.1)",
                          question["receiver"]["term"])
            self.assertEqual(question["sketches"], [{"if": "", "action": "decide"}])

    def test_context_order_and_shifted_result(self):
        out = render.run(render.balance_example())
        q = out["request"]
        self.assertIn("(ctx0 : ((v0 + v1) ≤ v2)) (h0 : (v3 ≤ v4))", q["target"])
        self.assertTrue(q["target"].endswith(" : (((v0 + v3) + v1) ≤ (v2 + v4))"))
        self.assertIn("nyAnswer (3 : Nat) (4 : Nat) (7 : Nat) (2 : Nat) (5 : Nat) (by decide) (by decide)",
                      q["receiver"]["term"])
        self.assertEqual(q["receiver"]["term"].count("nyAnswer"), 4)
        self.assertEqual([r["scope"] for r in out["refutations"]], ["context", "premises"])
        self.assertEqual(len(out["receiver"]["context"]), 1)

    def test_false_candidate_is_only_a_refutation_request(self):
        out = render.run(render.false_example())
        self.assertIsNone(out["request"])
        ref, = out["refutations"]
        self.assertEqual(ref["scope"], "candidate")
        self.assertIsNone(ref["index"])
        self.assertEqual(ref["assignment"], {"?v0": True, "?v1": False})
        self.assertEqual(ref["claim"], "∀ (v0 : Bool) (v1 : Bool), ((v0 && v1) = v0)")
        q = ref["request"]
        self.assertEqual(q["target"], ": (¬ ((true && false) = true))")
        self.assertIn("nyAnswer (alleged true false)", q["receiver"]["term"])
        self.assertIn("((Bool.not true) && false)", q["receiver"]["target"])
        self.assertEqual(q["receiver"]["target"].count("&&"), 5)
        self.assertFalse(out["grants_reuse"])

    def test_deleting_assumption_can_delete_a_quantifier(self):
        data = problem(lambda i: dict(premises=[["lt", str(i), str(i + 1)]],
                                      conclusion=["lt", "0", str(i + 1)]))
        out = render.run(data)
        self.assertEqual(out["binder_order"], ["?v0", "?v1"])
        weak, = out["refutations"]
        self.assertEqual(weak["assignment"], {"?v1": 0})
        self.assertEqual(weak["claim"], "∀ (v0 : Nat), ((0 : Nat) < v0)")
        self.assertIn("nyAnswer (alleged (0 : Nat))", weak["request"]["receiver"]["term"])

    def test_two_remaining_premises_share_the_same_valuation(self):
        data = render.example()
        rows = data["problem"]["fragments"] + data["problem"]["receivers"]
        for r in rows:
            r["context"] = [["le", "0", "0"]]
        out = render.run(data)
        for r in out["refutations"]:
            term = r["request"]["receiver"]["term"]
            self.assertIn("nyAnswer.2.2 (alleged", term)
            self.assertIn("nyAnswer.1 nyAnswer.2.1)", term)

    def test_binders_use_discovery_order_past_ten(self):
        def series(i):
            term = str(i)
            for k in range(1, 11):
                term = ["add", term, str(k + i)]
            return dict(conclusion=["lt", term, "100"])

        data = problem(series)
        data["problem"]["bound"] = 0
        q = render.run(data)["request"]
        self.assertEqual(re.findall(r"\((v\d+) : Nat\)", q["target"]), [f"v{i}" for i in range(11)])
        self.assertIn("nyAnswer " + " ".join(f"({n} : Nat)" for n in range(2, 13)), q["receiver"]["term"])

    def test_builtin_semantics_and_hygiene(self):
        def observation(i):
            x = str(i)
            p = ["lt", x, ["succ", x]]
            b = ["isTrue", ["bor", "false", ["bnot", "false"]]]
            a = ["eq", ["mul", x, "1"], ["max", x, ["min", "0", x]]]
            return dict(conclusion=["iff", ["implies", ["not", b], ["or", p, a]], ["and", p, a]])

        data = problem(observation)
        original = render.run(data)
        data["problem"]["fragments"][0].update(id="axiom", domain="run_cmd")
        data["problem"]["receivers"][0]["id"] = data["receiver"] = "sorry"
        altered = render.run(data)
        self.assertNotEqual(altered["source"], original["source"])
        self.assertEqual(altered["request"], original["request"])
        target = altered["request"]["target"]
        for token in (" → ", " ∧ ", " ∨ ", "¬ ", " ↔ ", " = ", " || ", "Nat.succ", "min ", "max ", " * "):
            self.assertIn(token, target)
        self.assertNotIn("sorry", target)

    def test_fail_closed_malformed_mismatched_false_or_vacuous_input(self):
        data = render.example()
        for changed in (None, {}, dict(data, schema="old"), dict(data, grants_reuse=True),
                        dict(data, receiver=[]), dict(data, receiver="disconnected")):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "Retry"):
                render.run(changed)
        for who, row, value in [("receivers", 0, ["le", "4", "3"]), ("fragments", 1, ["le", "4", "2"])]:
            d = render.example()
            d["problem"][who][row]["premises"][0] = value
            with self.assertRaises(ValueError):
                render.run(d)
        duplicate = render.example()
        duplicate["problem"]["receivers"][0] = dict(duplicate["problem"]["fragments"][0], id="p1")
        with self.assertRaisesRegex(ValueError, "distinct"):
            render.run(duplicate)
        impossible = problem(lambda i: dict(context=[["lt", str(i), "0"]], conclusion=["eq", "0", "0"]))
        with self.assertRaisesRegex(ValueError, "true assumptions"):
            render.run(impossible)
        small = problem(lambda i: dict(context=[["lt", "3", str(i + 4)]], conclusion=["lt", "0", str(i + 4)]))
        with self.assertRaisesRegex(ValueError, "nonvacuous"):
            render.run(small)
        small["problem"]["bound"] = 4
        self.assertIsNotNone(render.run(small)["request"])

    def test_no_custom_atoms_symbolic_sources_or_hidden_counterexample(self):
        data = problem(lambda i: dict(conclusion=["unsafe", str(i)]))
        data["problem"]["signature"] = {"unsafe": ["Nat", "Prop"]}
        with self.assertRaisesRegex(ValueError, "ground built-in"):
            render.run(data)
        data = problem(lambda i: dict(conclusion=["le", str(i), ["succ", str(i)]]))
        data["problem"]["fragments"][0].update(variables={"?x": "Nat"}, conclusion=["le", "?x", ["succ", "?x"]])
        with self.assertRaisesRegex(ValueError, "fragments"):
            render.run(data)
        data = problem(lambda i: dict(conclusion=["lt", str(i), "4"]))
        data["problem"]["receivers"].append(dict(id="extra", domain="distance", context=[], premises=[],
                                                   conclusion=["lt", "4", "4"]))
        with self.assertRaisesRegex(ValueError, "observed false"):
            render.run(data)
        data["problem"]["bound"] = 4
        self.assertIsNone(render.run(data)["request"])


if __name__ == "__main__":
    unittest.main()
