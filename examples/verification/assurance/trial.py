"""Reconcile the frozen selection, the Lean consumer and the independent game checker."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SKILL = "analyze-strategic-interactions"
RUNNER = HERE.parents[2] / "skills/engineering-mode/scripts/science.py"
QUESTION = "71f998e777b8b22c509e03f3b2222b31d8b9ea4d4804f47353954b89d9f03af8"
ORIGINAL = "e07b94ea93f1721d0709bb072bd1d2b4b6551127fad555026117534d11ce2949"
EMIT = """import FreshConsumer
open NyeStack.Observatory
def main : IO Unit := do
  for i in List.finRange 4 do
    for j in List.finRange 4 do
      let x := (i,j)
      let values := [i.val, j.val, (utility x).1, (utility x).2, welfare x]
      let gains := [false, true].flatMap fun b => (List.finRange 4).map (gain utility x b)
      IO.println (toString (values ++ gains))
"""


def need(ok, name, remedy):
    if not ok:
        raise ValueError(f"{name}: NYE-A2-06 transfer unconfirmed. {remedy} Run the transfer check again.")


def frozen(directory=HERE):
    raw = (directory / "trial.json").read_bytes()
    need(sha256(raw).hexdigest() == ORIGINAL, "trial.json", "Retain the original draw across repairs.")
    prior = json.loads(raw)
    protocol = (directory / "Trial.md").read_bytes()
    candidates = re.findall(r"^\| [0-5] \| ([-a-z]+) \|$", protocol.decode(), re.M)
    # The packaging pass removed a final empty line from 15 frozen sources.
    # Reconstruct the original bytes for selection. Replay always uses the shipped pins.
    files = {}
    for f in directory.glob("*.lean"):
        if f.name == "FreshConsumer.lean":
            continue
        raw = f.read_bytes()
        if sha256(raw).hexdigest() != prior["modules"].get(f.name):
            raw += b"\n"
        files[f.name] = sha256(raw).hexdigest()
    digest = sha256()
    for name in sorted(files):
        digest.update(name.encode() + b"\0" + bytes.fromhex(files[name]))
    index = int.from_bytes(digest.digest(), "big") % 6
    need(len(files) == 24 and len(candidates) == 6 and candidates[index] == SKILL
         and prior == dict(protocol_sha256=sha256(protocol).hexdigest(), index=index, modules=files,
                           selection_sha256=digest.hexdigest(), skill=SKILL),
         "Trial.md", "Check every original source or disclose the change and replay this same family.")
    question = (directory / "game.json").read_bytes()
    need(sha256(question).hexdigest() == QUESTION, "game.json", "Restore the preselected question.")
    return json.loads(question)["system"]


def expected(game):
    pay, objective = game["payoffs"], game["welfare"]
    for i, j in product(range(4), repeat=2):
        k = 4 * i + j
        gains = [max(0, pay[a * 4 + j][0] - pay[k][0]) for a in range(4)]
        gains.extend(max(0, pay[4 * i + a][1] - pay[k][1]) for a in range(4))
        yield [i, j, *pay[k], objective[k], *gains]


def observe(root, system, claim, accept):
    task, evidence = root / "problem.json", root / "evidence.json"
    task.write_text(json.dumps({"system": system, "claim": claim}))
    evidence.write_text('{"recompute":true}')
    cmd = [sys.executable, "-IB", RUNNER, SKILL, task, evidence,
           "--expect", sha256(task.read_bytes()).hexdigest(),
           "--expect-evidence", sha256(evidence.read_bytes()).hexdigest()]
    result = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=30)
    need(result.returncode == (0 if accept else 1), claim,
         f"Recheck the game and its claimed outcome. {result.stderr[-400:]}")
    receipt = json.loads(result.stdout)
    need(receipt["status"] == ("verified" if accept else "refuted"), claim,
         "Distinguish a refutation from an inconclusive run.")
    return receipt


def compare(root, live=None):
    game = frozen()
    rows = list(expected(game))
    if live is not None:
        need(json.dumps(live) == json.dumps(rows), "FreshConsumer.lean",
             "Reconcile both payoffs, the separate score and all eight gains per row.")
    evidence = []
    for size in (4, 3):
        menu = [r for r in rows if max(r[:2]) < size]
        system = dict(game, actions=[size, size], payoffs=[r[2:4] for r in menu], welfare=[r[4] for r in menu])
        optimum = max(system["welfare"])
        for r in menu:
            gains = [max(r[5:5 + size]), max(r[9:9 + size])]
            claim = dict(profile=r[:2], equilibrium=max(gains) == 0, optimal=r[4] == optimum)
            receipt = observe(root, system, claim, True)
            result = receipt["details"]
            need(result["gains"] == list(map(str, gains)) and result["welfare"] == str(r[4])
                 and result["profiles"] == size ** 2 and result["deviations"] == 2 * (size - 1)
                 and result["social_optimum"] == {"profile": [0, 0], "welfare": str(optimum)},
                 claim, "Compare every unilateral deviation with the unchanged opponent.")
            evidence.append({"size": size, **claim, "gains": gains, "problem": receipt["problem_sha256"]})
            if r[:2] == [1, 1]:
                need(gains == ([1, 1] if size == 4 else [0, 0]), claim, "Include exit in the full menu.")
    rejected = observe(root, game, {"profile": [1, 1], "equilibrium": True, "optimal": False}, False)
    need(rejected["details"]["gains"] == ["1", "1"], SKILL, "Reject the old stability claim after adding exit.")
    return {"selection": ORIGINAL, "question": QUESTION, "profiles": evidence, "control": rejected["status"],
            "checker": rejected["checker_sha256"], "runner": rejected["runner_sha256"]}
