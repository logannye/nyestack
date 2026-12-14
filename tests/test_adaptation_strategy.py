"""Exercise equilibrium and welfare separately through the scientific replay CLI."""

from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
RUNNER = SKILLS / "engineering-mode/scripts/science.py"
NAME = "analyze-strategic-interactions"
EXAMPLES = SKILLS / NAME / "examples"


def example():
    return json.loads((EXAMPLES / "problem.json").read_bytes())


class Strategy(unittest.TestCase):
    def run_cli(self, problem, status="verified", evidence=None, mode=NAME):
        if evidence is None:
            evidence = json.loads((EXAMPLES / "evidence.json").read_bytes())
        with tempfile.TemporaryDirectory() as wd:
            for name, obj in (("problem", problem), ("request", evidence)):
                (Path(wd) / name).write_text(json.dumps(obj))
            p = subprocess.run([sys.executable, "-IB", RUNNER, mode, "problem", "request"],
                               capture_output=True, text=True, cwd=wd, timeout=15)
        self.assertEqual(p.returncode, {"verified": 0, "invalid": 2}.get(status, 1), p.stderr + p.stdout[:500])
        if status == "invalid":
            self.assertFalse(p.stdout)
            self.assertNotIn("Traceback", p.stderr)
            return p.stderr
        answer = json.loads(p.stdout)
        self.assertEqual(answer["status"], status)
        return answer["checks"] if mode == "bundle" else answer["details"]

    def test_dominant_actions_and_social_cost(self):
        p = example()
        d = self.run_cli(p)
        self.assertEqual((d["deviations"], d["gain"], d["witness"]), (2, "0", None))
        self.assertEqual((d["equilibrium"], d["optimal"], d["welfare"]), (True, False, "2"))
        self.assertEqual(d["social_optimum"], dict(profile=[0, 0], welfare="10"))
        p["claim"]["optimal"] = True
        self.assertFalse(self.run_cli(p, "refuted")["optimal"])
        p["claim"]["profile"] = [0, 0]
        d = self.run_cli(p, "refuted")
        self.assertEqual((d["gain"], d["gains"]), ("2", ["2", "2"]))
        self.assertEqual(d["witness"], dict(player=0, action=1, before="3", after="5"))
        p["claim"].update(equilibrium=False, optimal=False)
        p["system"]["welfare"] = [-2000000, 2000000, 0, 0]
        changed = self.run_cli(p)
        for field in ("equilibrium", "gains", "witness"):
            self.assertEqual(changed[field], d[field])
        self.assertEqual(changed["social_optimum"], dict(profile=[0, 1], welfare="2000000"))

    def test_coordination_and_exact_cutoff(self):
        p = example()
        p["system"]["payoffs"] = [[5, 5], [0, 0], [0, 0], [1, 1]]
        self.run_cli(p)
        p["claim"].update(profile=[0, 0], optimal=True)
        self.run_cli(p)
        scale = 10**28
        p["system"]["payoffs"][2][0] = 5
        for delta in (-1, 0, 1):
            p["system"]["payoffs"][0][0] = f"{5 * scale - delta}/{scale}"
            d = self.run_cli(p, "refuted" if delta == 1 else "verified")
            self.assertEqual(d["gain"], str(Fraction(max(0, delta), scale)))
            self.assertEqual(d["witness"] is None, delta <= 0)

    def test_every_binary_payoff_game_at_every_profile(self):
        games = list(product((0, 1), repeat=8))
        observed = 0
        for start in range(0, len(games), 8):
            checks, oracle = [], {}
            for index, cells in enumerate(games[start:start + 8]):
                rows = [cells[2 * i:2 * i + 2] for i in range(4)]
                for k, (x, y) in enumerate(product(range(2), repeat=2)):
                    key = f"game-{index}-{k}"
                    left = cells[2 * (k ^ 2)] > cells[2 * k]
                    right = cells[2 * (k ^ 1) + 1] > cells[2 * k + 1]
                    gain = "1" if left or right else "0"
                    oracle[key] = (gain, ["1" if b else "0" for b in (left, right)])
                    p = example()
                    p["system"]["payoffs"] = rows
                    p["claim"].update(profile=[x, y], equilibrium=gain == "0", optimal=k == 0)
                    checks.append(dict(id=key, skill=NAME, problem=p))
            result = self.run_cli(dict(version=1, checks=checks), mode="bundle",
                                  evidence={key: dict(recompute=True) for key in oracle})
            self.assertEqual({k: (r["details"]["gain"], r["details"]["gains"]) for k, r in result.items()},
                             oracle)
            observed += len(result)
        self.assertEqual(observed, 1024)

    def test_asymmetric_actions_and_tied_optima(self):
        p = example()
        rows = [[0, 0, 0, 0] for _ in range(12)]
        rows[10] = [3, 0, 0, 0]
        rows[2] = [0, 0, 4, 0]
        rows[5] = [0, 0, 0, 2000000]
        rows[7] = [2000000] * 4
        p["system"].update(actions=[2, 1, 3, 2], payoffs=rows, welfare=["-1/3"] * 12)
        p["claim"].update(profile=[0, 0, 2, 0], equilibrium=False, optimal=True)
        d = self.run_cli(p)
        self.assertEqual((d["profiles"], d["deviations"]), (12, 4))
        self.assertEqual(d["gains"], ["3", "0", "4", "2000000"])
        self.assertEqual(d["witness"], dict(player=3, action=1, before="0", after="2000000"))
        self.assertEqual(d["social_optimum"], dict(profile=[0] * 4, welfare="-1/3"))
        p["system"].update(actions=[1, 1], payoffs=[[-2, -1]], welfare=[-3])
        p["claim"].update(profile=[0, 0], equilibrium=True)
        self.assertEqual(self.run_cli(p)["deviations"], 0)

    def test_limits_and_validation_before_budget(self):
        p = example()
        p["system"].update(actions=[64, 64], payoffs=[[1, 0]] * 4096, welfare=[1] * 4096)
        p["claim"].update(optimal=True)
        self.assertEqual(self.run_cli(p)["deviations"], 126)
        p["system"].update(actions=[64, 64, 2], payoffs=[[1, 0, 0]] * 8192, welfare=[1] * 8192)
        p["claim"].update(profile=[0, 0, 0])
        self.assertIn("4096", self.run_cli(p, "unresolved")["reason"])
        p["system"]["welfare"][-1] = True
        self.assertIn("system.welfare[8191]", self.run_cli(p, "invalid"))
        p["system"]["actions"] = [64, 64, 3]
        self.assertIn("system.actions", self.run_cli(p, "invalid"))

    def test_strict_schema(self):
        for scope, field, value, path in (
            ("system", "version", True, "system.version"), ("system", "kind", "chain", "system.kind"),
            ("system", "actions", [2, 0], "system.actions[1]"), ("system", "actions", [65, 1], "system.actions[0]"),
            ("system", "payoffs", [[0, 0]], "system.payoffs"), ("system", "payoffs", [[0]] * 4, "system.payoffs[0]"),
            ("system", "payoffs", [[0, "1/0"]] * 4, "system.payoffs[0][1]"),
            ("system", "welfare", [1, 2, 3], "system.welfare"), ("system", "extra", {}, "system"),
            ("claim", "profile", [2, 1], "claim.profile[0]"), ("claim", "profile", [0, False], "claim.profile[1]"),
            ("claim", "equilibrium", 1, "claim.equilibrium"), ("claim", "optimal", "false", "claim.optimal"),
            ("claim", "payoffs", [1, 2], "claim"),
        ):
            p = example()
            p[scope][field] = value
            self.assertIn(path, self.run_cli(p, "invalid"))
        for evidence in ({}, {"recompute": 1}, {"recompute": True, "actions": [1, 1]}):
            self.assertIn("evidence", self.run_cli(example(), "invalid", evidence))


if __name__ == "__main__":
    unittest.main()
