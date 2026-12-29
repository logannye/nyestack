"""Exercise scientific retrieval through the installed planner and proof reader."""

import json
from runpy import run_path
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
MODULE = "engineering-mode/scripts"
SCRIPTS = SKILLS / MODULE
DIJKSTRA = "NyeStack.Shortest.dijkstraCorrect"
NEGATIVE = "NyeStack.Shortest.negativeEdge"


def read(program, *args):
    result = subprocess.run([sys.executable, "-IB", program, *args], capture_output=True, timeout=45)
    if result.returncode or result.stderr:
        raise AssertionError(f"{program} {args} returned {result.returncode}. {result.stderr[:450]!r}")
    return json.loads(result.stdout)


def discover(*args):
    result = read(SCRIPTS / "proof_library.py", "explore", *args)
    if result["state"] != "inventory" or result["discovery"]["status"] != "open":
        raise AssertionError("Keep public discovery provisional until replay and receiving application.")
    return result["discovery"]


class DiscoveryRankingTests(unittest.TestCase):
    def test_registered_operations_have_local_evidence(self):
        shared = run_path(str(SCRIPTS / "research_cues.py"))
        ref = SCRIPTS.parent / "references"
        registry = json.loads((ref / "decision-registry.json").read_bytes())["decisions"]
        questions = json.loads((ref / "research-questions.json").read_bytes())["questions"]
        allowed = {term.casefold() for row in registry.values()
                   for term in [row["cue"], *row["terms"], *row.get("phrases", [])]}
        for i, (name, structures, *groups) in enumerate(shared["PATTERNS"]):
            with self.subTest(operation=name, row=i):
                self.assertIn(name, allowed, "Register the search phrase with the decision that checks it.")
                self.assertTrue(any(set(structures.split()) <= set(q["structures"]) for q in questions.values()),
                                "Use existing structures shared by a real question.")
                self.assertGreaterEqual(len(groups), 3)
                for group in groups:
                    for word in group.split():
                        self.assertRegex(word, "^[a-z]{3,}[*]?$")
        infer = shared["interpretations"]
        self.assertNotIn("linear quotient", infer("linear" + " filler" * 50 + " equivalent choice"))
        self.assertNotIn("linear quotient", infer("linear"))
        self.assertNotIn("linear quotient", infer("equivalent representatives"))
        self.assertIn("linear quotient", infer("a representative in a linear quotient"))

    def test_distinct_nearby_clues_survive_overlapping_roles(self):
        cues = run_path(str(SCRIPTS / "research_cues.py"))
        labels = [v[0] for v in cues["OPERATIONS"]]
        self.assertEqual(len(labels), len(set(labels)))
        assign = cues["evidence"]
        roles = {0: {"state": 1, "flow": 2}, 1: {"flow": 2}, 2: {"invariant": 3}}
        self.assertEqual(assign(roles, 1), ["state", "flow", "invariant"])
        self.assertEqual(assign(roles, 2), [])
        infer = cues["interpretations"]
        both = "Prove type preservation under beta reduction and check if arbitrary quantum states can be cloned."
        self.assertTrue({"type preservation", "no cloning"} <= infer(both).keys())
        self.assertIn("complete positivity", infer("Check positivity after an operation on half an entangled pair."))
        self.assertNotIn("complete positivity", infer("quantum" + " gap" * 47 + " state untouched"))

    def test_editing_requests_keep_independent_actions(self):
        route = run_path(str(SCRIPTS / "route.py"))
        for prompt in ["Draft a brief farewell letter to a colleague at the library.",
                       "Suggest names for a geometric walking group.",
                       "Format the title of a talk about quantum states with an untouched partner."]:
            with self.subTest(prompt=prompt):
                self.assertFalse(route["searchable"](prompt))
        for prompt in ["Proofread the title and prove type preservation under beta reduction.",
                       "Proofread this heading. Can a beta reduction preserve types?"]:
            with self.subTest(prompt=prompt):
                self.assertIn("type preservation", route["interpretations"](route["searchable"](prompt)))

    def test_quoted_edits_preserve_a_separate_scientific_request(self):
        route = run_path(str(SCRIPTS / "route.py"))
        statement = "Does beta reduction preserve types?"
        for prompt in [f"Please correct the grammar in ‘{statement}’ without checking the claim.",
                       f'Rewrite "{statement}" in active voice.',
                       f"Change the title «{statement}» to sentence case."]:
            with self.subTest(prompt=prompt):
                self.assertFalse(route["searchable"](prompt))
                view = discover("--query", prompt)
                for k in ("question_order", "law_order", "client_order", "interpretations"):
                    self.assertFalse(view[k])
        for prompt in [f"Proofread ‘{statement}’ and then prove it.",
                       f'Translate "{statement}" into Lean.',
                       f"Fix the spelling in the title. {statement}",
                       "Polish the heading and prove type preservation under beta reduction."]:
            with self.subTest(prompt=prompt):
                self.assertIn("type preservation", route["interpretations"](route["searchable"](prompt)))

    def test_text_requests_do_not_mask_a_question_to_be_answered(self):
        route = run_path(str(SCRIPTS / "route.py"))
        text = "Will a leaky neuron reach the threshold in finite time at critical drive?"
        sample = f"Fix the repeated word in “{text}”"
        for request in [
            sample + " and set the question in bold.",
            f"Could you say “{text}” in French?",
            f"The handout asks “{text}” Please polish the wording.",
            f"We are reading about {text.lower()} Draft a reminder for the group.",
        ]:
            with self.subTest(request=request):
                self.assertFalse(route["searchable"](request))
        for request in [
            sample + " Then answer the question.",
            sample + " and show why the bound holds.",
            f"Before rewriting this in active voice, check whether the claim holds. “{text}”",
            f"Translate “{text}” and solve it.",
            f"The handout asks “{text}” I need a proof.",
            f"Draft a reminder and work through this calculation. {text}",
        ]:
            with self.subTest(request=request):
                self.assertIn("neuron", route["searchable"](request).casefold())

    def test_separate_the_subject_of_an_edit_from_work_requested_alongside_it(self):
        route = run_path(str(SCRIPTS / "route.py"))
        find = route["searchable"]
        topic = "Can a quantum state be cloned?"
        for request, term in [
            ("Number the question. Then prove the union bound.", "union bound"),
            ("Proofread the title. Bound the variance of a sum.", "variance"),
            ("Find the translation taking the origin to a point.", "translation"),
            ("Proofread the title and formalize type preservation in Lean.", "preservation"),
            ("Translate C11 into Lean.", "c11"),
            (f"Proofread “{topic}” and answer it.", "quantum"),
        ]:
            with self.subTest(request=request):
                self.assertIn(term, find(request).casefold())
        separate = find(f"Proofread “{topic}” and prove the union bound.")
        self.assertIn("union bound", separate)
        self.assertNotIn("quantum", separate)
        self.assertFalse(find(f"Proofread “{topic}” for the Lean tutorial."))
        self.assertFalse(find(f"Proofread “{topic}” but do not give a proof."))
        self.assertFalse(find("Number the following question: Does beta reduction preserve types?"))

    def test_question_guides_require_distinct_local_clues(self):
        route = run_path(str(SCRIPTS / "route.py"))
        hint, index = (route["CUES"][name] for name in ("subject_hint", "subject_terms"))
        rows = {
            "M01": dict(subject="Finite map", question="Transport stable invariants", aliases=[],
                        fit="specific", guide="verify-theorem-correspondence"),
            "P01": dict(subject="Probability", question="Transport stationary measures", aliases=[],
                        fit="adjacent", guide="analyze-stochastic-dynamics"),
        }
        topics = index(rows, route["tokens"])
        self.assertIsNone(hint(topics, ["finite", "finite", "stable"]))
        self.assertIsNone(hint(topics, ["stable", "invariant", "map", "stationary", "measure", "probability"]))
        match = hint(topics, ["probability", "stationary", "measure"])
        self.assertEqual(match[0], rows["P01"]["guide"])
        self.assertIn("P01 (adjacent", match[1])
        rows["P01"]["fit"] = "general"
        self.assertIsNone(hint(index(rows, route["tokens"]), ["probability", "stationary", "measure"]))

    def test_question_map_damage_drops_hint_only(self):
        prompt = "Relate a dipole correlation to a Lorentzian spectral line."
        flags = ("plan", "--json", "--query", prompt, "--require", "verify-theorem-correspondence")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "skills"
            shutil.copytree(SKILLS, root)
            engine = root / "engineering-mode"
            path = engine / "references/research-questions.json"
            script = engine / "scripts/route.py"
            intact = read(script, *flags)
            path.write_bytes(path.read_bytes() + b" ")
            altered = read(script, *flags)
            self.assertIn("possible P37", str(intact["inspect"]))
            self.assertNotIn("possible P37", str(altered["inspect"]))
            for key in ("required", "ordering", "gate_args"):
                self.assertEqual(intact[key], altered[key])

    def test_informal_queries_never_decide_a_premise(self):
        prompts = [
            ("Can I insert an expression with a free variable under another binder?",
             "capture avoiding substitution", "formalize-mathematics", "M07"),
            ("An average of connected neighbours is repeated. Do the values agree eventually?",
             "averaging consensus", "analyze-collective-dynamics", "B42"),
            ("I round after each sum. Does the order affect the exact result?",
             "roundoff accumulation", "verify-numerics", "C91"),
            ("Does this rule on a quantum state still work with an untouched partner?",
             "complete positivity", "verify-quantum-channels", "P28"),
        ]
        for prompt, cue, guide, target in prompts:
            with self.subTest(cue=cue):
                flags = ("plan", "--json", "--query", prompt, "--require", "verify-theorem-correspondence")
                base = read(SCRIPTS / "route.py", *flags)
                full = read(SCRIPTS / "route.py", *flags, "--proofs")
                view = full.pop("proofs")
                self.assertEqual(base, full)
                self.assertEqual(base["required"], ["verify-theorem-correspondence"])
                self.assertIn(guide, {v["skill"] for v in base["inspect"]})
                self.assertEqual(view["status"], "open")
                self.assertIn(target, view["questions"])
                clues = view["interpretations"][cue]["clues"]
                self.assertTrue(all(word in prompt.lower() for word in clues))
                self.assertEqual(len(clues), len(set(clues)))
                for law in view["laws"].values():
                    self.assertEqual(law["unreported"], law["requires"])

    def test_editorial_and_other_tasks_stay_separate(self):
        for prompt in ["Replace the date on the notice with tomorrow.",
                       "Proofread this heading. A quantum state and its untouched partner.",
                       "Change the letter greeting from Alice to Bob."]:
            with self.subTest(prompt=prompt):
                result = read(SCRIPTS / "route.py", "plan", "--json", "--query", prompt, "--proofs")
                self.assertFalse(result["required"])
                self.assertFalse(result["proofs"]["interpretations"])
        prompt = "Replace the date on the notice. Can repeated averaging make all neighbors agree?"
        self.assertIn("averaging consensus", discover("--query", prompt)["interpretations"])

    def test_reader_failure_names_the_correct_recheck(self):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "question"
            path.write_text("{}")
            for action in ("generalize", "handoff", "progress"):
                flags = ["--trusted-local"] if action == "progress" else []
                refused = subprocess.run([sys.executable, "-IB", SCRIPTS / "proof_library.py", action,
                                          "--task", path, "--pin", "1" * 64, *flags], timeout=20,
                                         capture_output=True, text=True)
                self.assertEqual(refused.returncode, 1)
                self.assertFalse(refused.stdout)
                self.assertIn("NYE-READ-01", refused.stderr)
                self.assertIn("Rerun proof_library.py " + action, refused.stderr)
                self.assertNotIn("engine_read.py read", refused.stderr)


    def test_preserve_short_notation_and_alias_qualifiers(self):
        for cue, expected, fragment in [
            ("g-formula", {"B57", "M68"}, "the formula"),
            ("union bound", {"M62"}, "union"),
        ]:
            with self.subTest(cue=cue):
                self.assertEqual(set(discover("--query", cue)["questions"]), expected)
                self.assertFalse(discover("--query", fragment)["questions"])
        shared = "Prove that evaluation preserves types in the simply typed lambda calculus."
        for query in ("β-reduction", shared):
            self.assertEqual(set(discover("--query", query)["questions"]), {"C19", "M07"})
        self.assertEqual(set(discover("--query", "deterministic averaging")["questions"]), {"B42", "P96"})
        self.assertFalse(discover("--query", "Return a boolean")["questions"])
        self.assertFalse(discover("--query", "Fix only typo in Dijkstra")["questions"])
        self.assertFalse(discover("--query", "C110")["questions"])

    def test_question_relevance_survives_the_short_planner_list(self):
        questions = json.loads((SCRIPTS.parent / "references/research-questions.json").read_text())["questions"]
        for q, first in [
            ("Prove Dijkstra algorithm on a weighted graph", DIJKSTRA),
            (questions["C11"]["question"], DIJKSTRA),
            ("Dijkstra on non-negative edge weights", DIJKSTRA),
            ("Dijkstra on a graph without negative weights", DIJKSTRA),
            ("Dijkstra with a negative edge", NEGATIVE),
            ("C11 counterexample", NEGATIVE),
            ("Dijkstra with a negative-weight edge", NEGATIVE),
        ]:
            with self.subTest(query=q):
                view = read(SCRIPTS / "route.py", "plan", "--json", "--query", q, "--proofs")["proofs"]
                self.assertEqual(view["question_order"][0], "C11")
                self.assertEqual(view["client_order"][0], first)
                self.assertTrue(all("C11" in row["questions"] for row in view["clients"].values()))
                self.assertEqual(view["clients"][first]["status"], "requires-separate-provider-and-application")

        self.assertEqual(discover("--query", NEGATIVE)["client_order"][0], NEGATIVE)

    def test_reports_cannot_discharge_premises_or_override_structure(self):
        before = discover("--question", "B21")
        after = discover("--question", "B21", "--have", "initial-inclusion", "--have", "forward-step")
        self.assertEqual(before["law_order"][0], "abstract-interpretation")
        self.assertEqual(after["law_order"][0], "invariant-transfer")
        self.assertEqual(before["question_order"], after["question_order"])
        self.assertEqual(before["questions"], after["questions"])
        name = after["law_order"][0]
        self.assertEqual(before["laws"][name]["requires"], after["laws"][name]["requires"])
        self.assertEqual(after["laws"][name]["unreported"], ["safe-start", "inductive-step"])
        self.assertEqual(after["laws"][name]["status"], "requires-replay-and-application")
        args = ("--question", "C11", "--guide", "design-algorithms", "--theorem", DIJKSTRA)
        self.assertEqual(discover(*args, "--binder", "8=@0", "--binder", "9=List")["client_order"], [DIJKSTRA])
        self.assertFalse(discover(*args, "--binder", "9=@0", "--binder", "8=List")["clients"])
        self.assertFalse(discover(*args, "--structure", "charts")["clients"])

    def test_optional_reader_damage_preserves_ordinary_routing(self):
        flags = ("plan", "--json", "--query", "C11", "--require", "verify-theorem-correspondence")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "skills"
            shutil.copytree(SKILLS, root)
            scripts = root / MODULE
            route = scripts / "route.py"
            ordinary = read(route, *flags)
            self.assertIn("verify-theorem-correspondence", ordinary["required"])
            for path in [scripts / "proof_explore.py", scripts.parent / "references/advanced-shapes.json"]:
                with self.subTest(asset=path.name):
                    data = path.read_bytes()
                    path.write_bytes(data + b"\n)\n")
                    try:
                        result = read(route, *flags, "--proofs")
                    finally:
                        path.write_bytes(data)
                    self.assertEqual(result["proofs"]["status"], "unavailable")
                    self.assertIn("NYE-MAP-02", result["proofs"]["reason"])
                    self.assertIn(path.name, result["proofs"]["reason"])
                    self.assertNotIn("clients", result["proofs"])
                    for field in ("required", "gate_args", "state"):
                        self.assertEqual(result[field], ordinary[field])
                    restored = read(route, *flags, "--proofs")
                    self.assertEqual(restored["proofs"]["client_order"][0], DIJKSTRA)
