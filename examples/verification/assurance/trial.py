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
# Only these exact ports may stand in for the frozen source identities when reproducing the draw.
PORTS = {
    "Accounting.lean": "948903eeefed2a0f5671ec69ccf81238c9d22fbfdeacacd29d3162a108bc6b1b",
    "AdapterCases.lean": "1404ee4d7434c4b87982dfdc82a737f35eb6f6243ff00113e6d63ae5cecd399f",
    "ColorCodes.lean": "888ca53a53038ea4eefa7ee3468fd585ef510bbbc19d4e0092c3e76550b66ebb",
    "CommitCuts.lean": "acf6458a32f39186a96d314cebff21a4e24a14eec4cddda638688466a37f3c94",
    "Enclosures.lean": "56452dd6e17c3259c08e05cec7ad2a18ef85320e6e4a6dda102987f87aca1ae5",
    "FiniteSums.lean": "e6f1d02b3ca1fed7500976d2ad5bf6dcac32f6b793bb895af8ef81bc207d4bc3",
    "LinearBounds.lean": "ab6170b953bb1beda2e7fed9cde010d454f43d96e5377d4f15c75843a560c15b",
    "ModelBridges.lean": "7608bdbd53e96fad3cd41c58622ebfb0651e43d6142ccdb62eb1c84674e3474d",
    "ObservationPolicy.lean": "9159c950b1937c3d37950de1ddf084bd48614f750c807c2d42b16af87edee5c9",
    "PrefixCover.lean": "c27b392aa26b6658e10d6fb37455892ea8c6973f52e07b758e565ec07068750e",
    "ReachValue.lean": "a5e75615bcd6ee1e302744f37676581222ac55d0784adaf7b46ed15685e04a5d",
    "Recipient.lean": "2f5a231ccd179ba7d3eeb19b8c376777ec6b321432b29033d3339c2cf7d54102",
    "Resolution.lean": "ae5e83a04068fe622a7b89ad0837c9638851f38bad6a511a996704158a42e7fc",
    "RouteProof.lean": "ba117b81fbf9604c2cf2e5dcf9e75858858a75adaf9cf5279834c49ba7899178",
    "SupportPaths.lean": "7e00ebd865d9c3d7c06294151314a96caa953992387e7a9aab73d4d067cd2e16"
}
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
        if f.name in PORTS:
            need(sha256(raw).hexdigest() == PORTS[f.name], f.name,
                 "Restore the reviewed compiler port before checking the original selection.")
            files[f.name] = prior["modules"][f.name]
            continue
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
