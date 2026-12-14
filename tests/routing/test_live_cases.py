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


def numbers(prompt):
    return [int(v) for v in re.findall(r"[0-9]+", prompt)]


def rows(prompt):
    start = prompt.index("[[")
    end = prompt.index("]]", start) + 2
    return json.loads(prompt[start:end])


class LiveCases(unittest.TestCase):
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
