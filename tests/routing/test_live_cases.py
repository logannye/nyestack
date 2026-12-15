"""Independently solve the generated prompts without reading the generator's private inputs."""

from decimal import Decimal
import json
from pathlib import Path
import re
from runpy import run_path
import unittest


SKILLS = Path(__file__).resolve().parents[2] / "skills"
CASES = SKILLS / "qualify-agent-workflows/scripts/trial_cases.py"
generate = run_path(str(CASES))["generate"]
system_one = run_path(str(CASES.with_name("system_one_cases.py")))["generate"]


def numbers(prompt):
    return [int(v) for v in re.findall(r"[0-9]+", prompt)]


def rows(prompt):
    start = prompt.index("[[")
    end = prompt.index("]]", start) + 2
    return json.loads(prompt[start:end])


class LiveCases(unittest.TestCase):
    def test_system_one_roster_and_disclosure(self):
        roster = system_one(5079)
        self.assertEqual(roster, system_one(5079))
        self.assertNotEqual(roster, system_one(5078))
        self.assertEqual([c["id"] for c in roster], ["jev", "encoder", "edit", "jev-named"])
        jev, encoder, edit, named = (c["steps"][0] for c in roster)
        shared = {"build-with-system-one", "prepare-system-one-evidence", "compose-system-one-workflows",
                  "validate-system-one-signals", "verify-contracts"}
        self.assertEqual(set(encoder["skill"].values()), shared)
        self.assertEqual(set(jev["skill"].values()), shared | {
            "integrate-jev-api", "design-system-one-questions", "evaluate-system-one-decisions"})
        self.assertEqual([c.get("variant", "natural") for c in roster], ["natural"] * 3 + ["named"])
        names = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
        for step in (jev, encoder, edit):
            self.assertFalse(any(skill in step["prompt"] for skill in names))
        self.assertIsNone(edit["skill"])
        words = edit["prompt"].split('"')[1].split()
        self.assertEqual(edit["check"]["position"], words.index("scroe.") + 1)
        self.assertEqual(edit["answer"]["sentence"], " ".join(words).replace("scroe.", "score."))
        self.assertTrue(named["prompt"].endswith(jev["prompt"]))
        self.assertTrue(all(skill in named["prompt"] for skill in jev["skill"].values()))
        self.assertEqual(dict(named, prompt=jev["prompt"]), jev)

    def test_system_one_ticket_replay_from_visible_values(self):
        outcomes = set()
        for seed in range(64):
            step = system_one(seed)[0]["steps"][0]
            prompt = step["prompt"]
            cutoff = numbers(prompt)[0]
            handbook, tickets = map(json.loads, re.findall(r"\[\[.*?\]\]", prompt))
            capacity = int(re.search(r"capacity (\d+)", prompt)[1])
            masses = json.loads(re.search(r"masses (\[.*?\])", prompt)[1])
            self.assertEqual(sum(masses), 100)
            valid, wrong, missing, priority = [], [], [], []
            for key, selected, fit_a, fit_b, risk in tickets:
                if risk is None:
                    missing.append(key)
                elif risk >= 70:
                    priority.append(key)
                elif {"A": fit_a, "B": fit_b}[selected] >= 70:
                    valid.append(key)
                elif max(fit_a, fit_b) >= 70:
                    wrong.append(key)
            self.assertEqual((len(missing), len(wrong)), (1, 1))
            reviews = len(tickets) - len(valid)
            self.assertEqual(step["check"], dict(owner="code", predicate="Noul", tail=sum(masses[1:]),
                             revision=max(n for n, t in handbook if t <= cutoff), missing=missing[0],
                             priority=sorted(priority), reviews=reviews, witness=wrong[0]))
            self.assertEqual(step["answer"], dict(automatic=sorted(valid), within_budget=reviews <= capacity))
            outcomes.add((reviews, reviews <= capacity))
        self.assertEqual(outcomes, {(3, True), (3, False), (4, True), (4, False)})

    def test_system_one_encoder_replay_from_visible_values(self):
        hits = set()
        for seed in range(64):
            step = system_one(seed)[1]["steps"][0]
            prompt = step["prompt"]
            cutoff, qx, qy, version = numbers(prompt)[:4]
            target = int(re.search(r"relevant ID is (\d+)", prompt)[1])
            visible = {key: (v, qx * x + qy * y) for key, t, v, x, y in rows(prompt) if t <= cutoff}
            scores = {key: dot for key, (v, dot) in visible.items() if v == version}
            top = max(scores, key=scores.get)
            witness, = visible.keys() - scores.keys()
            self.assertGreater(visible[witness][1], scores[top])
            self.assertEqual(step["check"], dict(meaning="similarity", visible=sorted(visible),
                             eligible=sorted(scores), score=scores[top], witness=witness))
            self.assertEqual(step["answer"], dict(top=top, hit=top == target))
            hits.add(top == target)
        self.assertEqual(hits, {True, False})

    def test_private_roster_and_solo_shape(self):
        sample = generate(11)
        self.assertEqual(sample, generate(11))
        self.assertNotEqual(sample, generate(12))
        self.assertEqual(json.loads(json.dumps(sample)), sample)
        self.assertEqual([c["id"] for c in sample], ["edit", "systems", "research", "neighbor", "theory"])
        self.assertEqual([len(c["steps"]) for c in sample], [1, 2, 1, 1, 1])
        names = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
        for case in sample:
            for step in case["steps"]:
                self.assertEqual((step["worker"], step["generation"]), ("solo", 1))
                self.assertTrue(all(name not in step["prompt"] for name in names))
                if case["id"] != "edit":
                    self.assertIn(step["skill"], names)
        with self.assertRaises(ValueError):
            generate(True)

    def test_copy_control(self):
        sample = generate(11)[0]["steps"][0]
        self.assertIsNone(sample["skill"])
        self.assertEqual(sample["check"], {"position": 5})
        self.assertEqual(sample["answer"], {"sentence": "The weekly export usually starts before midnight."})
        for seed in range(64):
            step = generate(seed)[0]["steps"][0]
            words = step["prompt"].split('"')[1].split()
            result = step["answer"]["sentence"].split()
            self.assertEqual(len(words), len(result))
            changed = [i for i, word in enumerate(words, 1) if result[i - 1] != word]
            self.assertEqual(changed, [step["check"]["position"]])
            self.assertIn(result[changed[0] - 1], {"starts", "finishes", "completes", "arrives"})

    def test_comparison_and_incident_are_separate(self):
        branches = set()
        for seed in range(64):
            run, incident = generate(seed)[1]["steps"]
            self.assertEqual(run["skill"], "measure-performance")
            self.assertEqual(incident["skill"], "design-retries")
            self.assertNotRegex(run["prompt"], r"tenant|posted|pending|timed out|resend")
            offered, seconds, a, extra, b, duplicates, percent = numbers(run["prompt"])
            target = Decimal(a - extra) / seconds * (1 + Decimal(percent) / 100)
            needed = next(k for k in range(offered + 1) if Decimal(k) / seconds >= target)
            self.assertEqual(run["check"], {"old": a - extra, "new": b - duplicates})
            self.assertEqual(run["answer"], {"target": needed, "met": b - duplicates >= needed})
            tenant, key = numbers(incident["prompt"])[:2]
            matches = [(i, row[2]) for i, row in enumerate(rows(incident["prompt"]), 1)
                       if row[:2] == [tenant, key]]
            self.assertEqual(len(matches), 1)
            i, status = matches[0]
            self.assertEqual(incident["check"], {"row": i, "status": status})
            action = {"posted": "recover_receipt", "pending": "poll_original"}[status]
            self.assertEqual(incident["answer"], {"resend": False, "action": action})
            branches.add((status, run["answer"]["met"]))
        self.assertEqual(len(branches), 4)
        run = generate(11)[1]["steps"][0]
        old, new = numbers(run["prompt"])[2:6:2]
        self.assertGreater(100 * new, 105 * old)
        self.assertEqual(run["answer"], {"target": 819, "met": False})

    def test_one_minute_counterfactual_flips_eligibility(self):
        orientations = set()
        for seed in range(64):
            first, second = [case["steps"][0] for case in generate(seed)[2:4]]
            a, b = first["prompt"], second["prompt"]
            cutoff = numbers(a)[0]
            self.assertEqual(a.replace(str(cutoff + 1), str(cutoff)), b.replace(str(cutoff + 1), str(cutoff)))
            self.assertEqual(sum(x != y for x, y in zip(numbers(a), numbers(b))), 1)
            orientations.add(first["answer"]["valid"])
            self.assertNotEqual(first["answer"]["valid"], second["answer"]["valid"])
            self.assertNotEqual(first["answer"]["prediction"], second["answer"]["prediction"])
            for step in (first, second):
                self.assertEqual(step["skill"], "audit-data-exposure")
                prompt = step["prompt"]
                offset = int(re.search(r"plus (\d+)", prompt)[1])
                available = {v: x for v, t, x in rows(prompt) if t <= cutoff}
                value = available[max(available)]
                self.assertEqual(step["check"], {"eligible": sorted(available), "reading": value})
                self.assertEqual(step["answer"], {"valid": max(available) == 2, "prediction": value * 2 + offset})
        self.assertEqual(orientations, {False, True})

    def test_optimality_against_full_domain(self):
        for seed in range(64):
            step = generate(seed)[-1]["steps"][0]
            self.assertEqual(step["skill"], "certify-optimization")
            a, u, b, v, c, d, fee = numbers(step["prompt"])
            feasible = {(x, y): c * x + d * y - fee for x in range(v + 1) for y in range(u + 1)
                        if a * x + y <= u and x + b * y <= v}
            optimum = max(feasible.values())
            winners = [pair for pair, score in feasible.items() if score == optimum]
            witness = step["check"]
            self.assertEqual(winners, [(witness["x"], witness["y"])])
            p, q = witness["p"], witness["q"]
            self.assertTrue(min(p, q) >= 0)
            self.assertEqual((a * p + q, p + b * q), (c, d))
            self.assertEqual(p * u + q * v - fee, optimum)
            self.assertEqual(step["answer"], {"maximum": optimum, "unique": len(winners) == 1})


if __name__ == "__main__":
    unittest.main()
