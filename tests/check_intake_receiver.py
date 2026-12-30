"""Reopen an instantiated question, replay its limit and check independent receiving uses."""

import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
S = HERE.parent / "skills/engineering-mode/scripts"
sys.path.insert(0, str(S))
import intake_replay as replay
from proof_optional import dependencies

NAME = "Receiving"
SOURCE = HERE / "intake/Receiving.lean.txt"
USES = {
    "retainedNoise": "NyeStack.Intake.Mass.factorizedRisks",
    "stoppedUse": "NyeStack.Intake.Mass.binaryConsequences",
    "allowed": "NyeStack.Intake.Mass.binaryRecovery",
    "divergence": "NyeStack.Intake.Experiment.infiniteAgreement",
}
REJECT = """import Receiving
open Receiving
example : ∃ r : Bool → PMF Bool, ∀ b, ((rows b).bind lossy).bind r = rows b :=
  allowed rows lossy Receiving.divergence Receiving.divergence
"""


def handoff(digest):
    """The missing support inclusion is false. No partial binding can prove the claim."""
    terms = ["Bool", "Bool", "MeasurableSpace Bool", "MeasurableSpace Bool",
             "MeasurableSingletonClass Bool", "MeasurableSingletonClass Bool", "Finite Bool", "Finite Bool",
             "Receiving.rows", "Receiving.lossy", None, "Receiving.divergence"]
    context = replay.key([digest, terms])

    def read(checkpoint=None, bindings=()):
        args = [sys.executable, "-IB", S / "intake.py", "handoff", "binary-recovery", "--context", context]
        if checkpoint is not None:
            args.append("--resume")
        for value in bindings:
            args.extend(["--bind", value])
        raw = subprocess.check_output(args, input=replay.encode(checkpoint), timeout=120)
        answer = json.loads(raw)
        replay.require(answer["authority"] == "none" and answer["state"] == "premises-open",
                       NAME, "Leave the false support premise open across restarts.")
        return answer

    result = read()
    while len(result["gaps"]) > 1:
        bindings = []
        for gap in result["gaps"]:
            i = gap["slot"]
            if gap["ticket"] and terms[i] is not None:
                artifact = replay.key([digest, i, terms[i]])
                bindings.append(f"{i}={gap['ticket']}:{artifact}")
        replay.require(bindings, NAME, "Check binder order and the repeated witness indices for this model.")
        result = read(result["checkpoint"], bindings)
    resumed = read(result["checkpoint"])
    gap, = result["gaps"]
    replay.require(resumed == result and gap["slot"] == 10 and gap["name"] == "support"
                   and gap["type"] == "(model false).support ⊆ (model true).support",
                   NAME, "Reopen the exact directed inclusion after binding both rows and the channel.")
    return result


def check(lib, lean, dest, paths):
    raw = SOURCE.read_bytes()
    replay.require(replay.imports(raw) == ["Combined"], NAME, "Import the joint verified profile.")
    src = dest / "Receiving.lean"
    with src.open("xb") as stream:
        stream.write(raw)
    env = dict(LEAN_NUM_THREADS="1", HOME=str(dest), TMPDIR=str(dest), LANG="C.UTF-8",
               PATH=str(lean.parent) + os.pathsep + os.defpath, LEAN_PATH=os.pathsep.join([str(dest), *paths]))

    def invoke(*args):
        return subprocess.check_output(args, cwd=dest, env=env, timeout=600, stdin=subprocess.DEVNULL)

    invoke(lean, "-j1", "-DwarningAsError=true", "-o", "Receiving.olean", src.name)
    kernel = replay.kernel_line(NAME, invoke(lean.with_name("leanchecker"), "-v", NAME), {NAME})
    frame, values = replay.compact(invoke(lean, "-j1", "--run", "Observe.lean", NAME), NAME)
    direct, exports, edges = replay.proof_optional.observation(NAME, frame)
    digest = replay.sha(raw)
    observed = dict(sha256=digest, kernel=kernel, exports=exports, proofs=values, edges=edges)
    replay.records.validate_proofs({NAME}, {NAME: observed}, {NAME: digest})
    replay.require(direct == ["Combined"] and exports["Receiving.noSupport"]["kind"] == "theorem",
                   NAME, "Check the refutation in the same joint environment.")
    for example, target in USES.items():
        name = NAME + "." + example
        replay.require(exports[name]["kind"] == "theorem" and target in dependencies(values, name),
                       name, "Rebuild this typed use of " + target + " and recheck its proof term.")
    rejected = replay.check_controls({"Singular": REJECT}, dest, lean, env)
    pending = handoff(digest)
    replay.require(SOURCE.read_bytes() == src.read_bytes() == raw, NAME, "Discard the run after source changes.")
    lib.recheck()
    return dict(receiver=observed, rejected=rejected, pending=pending, uses=USES)
