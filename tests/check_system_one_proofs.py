"""Verify a System One assignment theorem, compare the Python guard and replay bounded delivery."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import runpy
import subprocess
import tempfile


SKILL = Path(__file__).resolve().parents[1] / "skills/build-with-system-one"
POLICY = SKILL / "scripts/policy.py"
FORMAL = SKILL / "formal"
JAR_DIGEST = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
AXIOMS = "'SystemOne.eligible_exact' depends on axioms: [propext, Quot.sound]"
PROBE = """
example (c r : Nat) (auth vacant : Bool) (w i : Nat) (risk fit : Option Nat) :
    SystemOne.eligible c r auth vacant w i risk fit = true ↔
    auth = true ∧ vacant = true ∧ 0 < c ∧ r = c ∧ w ≤ 1 ∧ i = w ∧
    ∃ p q, risk = some p ∧ fit = some q ∧ p ≤ 1000 ∧ 9000 ≤ q ∧ q ≤ 10000 :=
  SystemOne.eligible_exact c r auth vacant w i risk fit

#eval show IO Unit from do
  let mut bits := ""
  for c in [1, 2] do
    for r in [1, 2] do
      for auth in [false, true] do
        for vacant in [false, true] do
          for w in [0, 1, 2] do
            for i in [0, 1, 2] do
              for p in [none, some 0, some 999, some 1000, some 1001, some 10000] do
                for q in [none, some 0, some 8999, some 9000, some 9001, some 10000, some 10001] do
                  bits := bits.push (if SystemOne.eligible c r auth vacant w i p q then '1' else '0')
  IO.println bits
"""


def guard_inputs():
    return product(
        [1, 2], [1, 2], [False, True], [False, True], [0, 1, 2], [0, 1, 2],
        [None, 0, 999, 1000, 1001, 10000], [None, 0, 8999, 9000, 9001, 10000, 10001]
    )


def guard_bits(policy):
    for c, r, grant, vacant, w, i, p, q in guard_inputs():
        reading = policy["Reading"]("ticket", r, w, i, p, q)
        yield "1" if policy["eligible"](c, grant, vacant, reading) else "0"


def check_lean(lean, policy):
    version = subprocess.check_output([lean, "--version"], timeout=10, text=True)
    if "version 4.37.1," not in version or "commit 6be762c4573d467cf3159beda61a8e74cc269a36," not in version:
        raise ValueError(f"Policy.lean: replay with Lean 4.37.1. Got {version}")
    raw = (FORMAL / "Policy.lean").read_bytes()
    registry = json.loads((SKILL / "examples/enrollment/contracts.json").read_bytes())
    checks = registry["contracts"]["ticket-assignment"]["stages"]["merge"]["checks"]
    if sha256(raw).hexdigest() != checks["guard"]["rule"]["statement_sha256"]:
        raise ValueError("Policy.lean: digest differs from enrollment. Review changes and repin the approved file.")
    source = raw.decode("utf-8")
    bits = "".join(guard_bits(policy))
    with tempfile.TemporaryDirectory() as wd:
        command = [lean, "-DwarningAsError=true", "--stdin"]
        good = subprocess.run(command, cwd=wd, input=source + PROBE, timeout=45, text=True, capture_output=True)
        lines = good.stdout.splitlines()
        if good.returncode or len(lines) != 2 or lines[0] != AXIOMS or good.stderr:
            raise RuntimeError("Policy.lean: check eligible_exact, its axioms and the evaluation probe.\n"
                               + good.stdout + good.stderr)
        if len(lines[1]) != 6048 or lines[1].count("1") != 36:
            raise ValueError("Policy.lean: restore 6,048 test inputs and 36 allowed witnesses")
        for case, formal, observed in zip(guard_inputs(), lines[1], bits, strict=True):
            if formal != observed:
                raise ValueError(f"policy.py: eligible disagrees for {case}. Restore the Lean result {formal}.")
        mutant = source.replace("decide (r ≤ 1000)", "decide (r < 1000)")
        bad = subprocess.run(command, cwd=wd, input=mutant, timeout=45, text=True, capture_output=True)
        witness = "eligible 1 1 true true 0 0 (some 1000) (some 9000) = true"
        if bad.returncode != 1 or f"{witness} is false" not in " ".join(bad.stdout.split()):
            raise RuntimeError("Policy.lean: the strict guard must lose the legal boundary\n" + bad.stdout)
    print(AXIOMS)
    print("Lean and Python agreed on 6,048 inputs. Lean rejected the strict risk cutoff.")


def recipient_states(policy):
    """Exercise each event from one witness history per projected state through Ticket.commit."""
    ticket, reading = policy["Ticket"], policy["Reading"]
    start = (1, True, 0, 0, 0, 0, False, False)
    paths = {start: ()}
    todo = [start]
    while todo:
        state = todo.pop()
        current, granted, count = state[:3]
        actions = []
        if current == 1:
            actions.append("correct")
        if granted:
            actions.append("revoke")
        for r, w in product(range(1, current + 1), (0, 1)):
            actions.extend([reading("ticket", r, w, w, 1000, 9000),
                            reading("ticket", r, w, w, None, 9000),
                            reading("ticket", r, w, 1 - w, 1000, 9000)])
        for event in actions:
            recipient = ticket("ticket", authorized=True)
            for prior in paths[state]:
                if prior in ("correct", "revoke"):
                    getattr(recipient, prior)()
                else:
                    recipient.commit(prior)
            before = recipient.assignments()
            expected = before
            if event in ("correct", "revoke"):
                getattr(recipient, event)()
                successor = (current + (event == "correct"), granted and event != "revoke", *state[2:])
            else:
                accepted = granted and current == event.revision and not count and (
                    event.risk is not None and event.winner == event.fit_for)
                outcome = recipient.commit(event)
                if (outcome == "assigned") != accepted:
                    raise ValueError(f"Ticket.commit: {event} from {state} gave {outcome}. Check every guard.")
                successor = state
                if accepted:
                    expected = (event,)
                    successor = (current, granted, 1, event.revision, event.winner, current, granted, True)
            if len(before) != count or recipient.assignments() != expected:
                raise ValueError(f"Ticket.assignments: repair the delivery log after {event} from {state}")
            if successor not in paths:
                paths[successor] = paths[state] + (event,)
                todo.append(successor)
    if len(paths) != 16:
        raise RuntimeError(f"Ticket: expected 16 reachable states, got {len(paths)}. Check bounds and coverage.")
    return set(paths)


def state_tuple(body):
    def read(key):
        boolean = key in {"granted", "hadGrant", "valid"}
        pattern = "TRUE|FALSE" if boolean else r"\d+"
        values = re.findall(rf"\b{key}\s*(?:=|\|->)\s*({pattern})\b", body)
        if len(values) != 1:
            raise ValueError(f"Delivery.tla: expected a unique {key} field in {body}")
        return values[0] == "TRUE" if boolean else int(values[0])
    return tuple(map(read, ("current", "granted", "count", "revision", "winner", "atCommit", "hadGrant", "valid")))


def check_tlc(java, jar, policy):
    if sha256(jar.read_bytes()).hexdigest() != JAR_DIGEST:
        raise ValueError("Use the TLC v1.7.4 release pinned in formal-examples.yml")
    config = (FORMAL / "Delivery.cfg").read_text()
    if config.split() != "INIT Init NEXT Next INVARIANT Safe".split():
        raise ValueError("Delivery.cfg: restore Init, Next and Safe before checking delivery")
    model = (FORMAL / "Delivery.tla").read_text()
    expected = recipient_states(policy)
    controls = {
        "count = 0": lambda s: s[2] == 2,
        "granted": lambda s: s[6] is False,
        "current = r": lambda s: s[3] == 1 and s[5] == 2,
        "ok": lambda s: s[7] is False,
    }
    for guard in [None, *controls]:
        with tempfile.TemporaryDirectory() as wd:
            work = Path(wd)
            source = model
            if guard:
                prefix, suffix = model.split("Deliver(r, w, ok) ==")
                marker = "    /\\ " + guard + "\n"
                if suffix.count(marker) != 1:
                    raise ValueError(f"Delivery.tla: restore one isolated {guard} mutation target")
                source = prefix + "Deliver(r, w, ok) ==" + suffix.replace(marker, "")
            (work / "Delivery.tla").write_text(source)
            (work / "Delivery.cfg").write_text(config)
            cmd = [java, "-Xmx256m", "-XX:+UseParallelGC", "-jar", jar, "-workers", "1", "-fp", "0",
                   "-dump", "states", "-config", "Delivery.cfg", "Delivery.tla"]
            result = subprocess.run(cmd, cwd=wd, text=True, timeout=45,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            out = result.stdout
            if guard:
                trace = re.split(r"^State \d+:.*\n", out, flags=re.M)[1:]
                if (result.returncode != 12 or "Invariant Safe is violated." not in out
                        or not trace or not controls[guard](state_tuple(trace[-1]))):
                    raise RuntimeError(f"Delivery.tla: expected a concrete violation after dropping {guard}\n{out}")
                print(f"TLC caught the missing {guard} guard")
                print(out[out.index("State 1:"):].split("states generated")[0].rsplit("\n", 1)[0])
            else:
                if (result.returncode or "Model checking completed. No error has been found." not in out
                        or "35 states generated, 16 distinct states found, 0 states left on queue." not in out):
                    raise RuntimeError("Delivery.tla: check Safe and complete the published bounds\n" + out)
                states = re.split(r"^State \d+:\n", (work / "states.dump").read_text(), flags=re.M)[1:]
                if len(states) != 16 or set(map(state_tuple, states)) != expected:
                    raise RuntimeError("Delivery.tla: compare reachable states with Ticket.commit and its ledger")
                print("All 16 TLC states match the projected Python recipient states.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True, type=Path)
    parser.add_argument("--java", default="java")
    parser.add_argument("--tla-jar", required=True, type=Path)
    args = parser.parse_args()
    implementation = runpy.run_path(str(POLICY))
    check_lean(args.lean.resolve(strict=True), implementation)
    check_tlc(args.java, args.tla_jar.resolve(strict=True), implementation)
