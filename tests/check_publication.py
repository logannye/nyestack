"""Compare the kernel-checked publication rule with the actual local history transition."""

from itertools import product
import json
from pathlib import Path
from runpy import run_path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
F = run_path(str(ROOT / "tests/lean_contract.py"))
E = run_path(str(ROOT / "skills/engineering-mode/scripts/project_events.py"))
LEAN = ROOT / "examples/verification/formal/Publication.lean"


def accepted(case):
    phase, plan, lease, worker, attempt, time, used = case

    def label(n):
        return "other" if n else "current"

    slot = {"active": "current", "lease": "current", "worker": "current", "attempt": "current",
            "phase": phase, "expires": 10}
    public = {"effect": {}} if used else {}
    record = {"action": "publish", "destination": "local", "worker": label(worker), "attempt": label(attempt),
              "time": time, "active": label(plan), "lease": label(lease), "operation": "effect", "version": 1,
              "selection": {"out": "ref"}, "support": ["ref"], "artifacts": {"out": "a" * 64}, "policy": "policy"}
    slot["plan"] = {"version": 1, "outputs": {"out": {}}}
    try:
        E["transition"]({"local": slot}, set(), public, "event", record, "policy",
                        {"ref": {"files": {"artifact": "a" * 64}}})
    except ValueError:
        if slot["phase"] != phase or ("effect" in public) != used:
            raise ValueError(f"{case}: rejection changed the registry. Preserve the original effect.")
        return False
    if public.get("effect") != record or slot["phase"] != "published":
        raise ValueError(f"{case}: missing publication. Check the destination transition.")
    return True


def check(lean):
    cases = list(product(("ready", "assigned", "published", "retired"), *([(0, 1)] * 4), (9, 10, 11), (False, True)))
    values = []
    for phase, plan, lease, worker, attempt, time, used in cases:
        values.append(f"Publication.permits {str(phase == 'assigned').lower()} ⟨0,0,0,0⟩ "
                      f"⟨{plan},{lease},{worker},{attempt}⟩ {time} 10 {str(used).lower()}")
    blocks = []
    for i in range(0, len(values), 24):
        body = ",\n".join(values[i:i+24])
        blocks.append(f'#eval IO.println ("SCHEDULE " ++ toString [{body}])')
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run([lean, "-DwarningAsError=true", "--stdin"], cwd=folder, text=True, timeout=60,
                              capture_output=True, input=LEAN.read_text() + "\n" + "\n".join(blocks) + "\n")
    if done.returncode:
        raise ValueError(f"{LEAN}: repair the publication model and rerun. {done.stdout[-800:]}")
    model = [x for line in done.stdout.splitlines() if line.startswith("SCHEDULE ") for x in json.loads(line[9:])]
    if len(model) != len(cases) or sum(model) != 1:
        raise ValueError(f"{LEAN}: restore one positive schedule and every rejected neighbor")
    for case, result in zip(cases, model):
        if result is not accepted(case):
            raise ValueError(f"{case}: publication disagrees with Lean. Reconcile project_events.py and rerun.")
    print(f"Matched all {len(cases)} normalized grants including expiry, replacement, revocation and lost replies.")


if __name__ == "__main__":
    check(F["pinned_lean"]())
