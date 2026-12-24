"""Interrupt real writes, compare the durable record independently and challenge program/model agreement."""

import argparse
from copy import deepcopy
from itertools import product
import json
import os
from pathlib import Path
from runpy import run_path
import selectors
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TEST = run_path(str(ROOT / "tests/check_engine_use.py"))
require, Project, identity = (TEST[k] for k in ("require", "Project", "identity"))
CRASH = 75


def child():
    """Inject at actual SQL boundaries in a disposable child. No production fault switches."""
    _, _, cut, script, *args = sys.argv
    original = sqlite3.connect

    class Connection(sqlite3.Connection):
        writing = False

        def execute(self, sql, *values):
            if sql == "BEGIN IMMEDIATE":
                self.writing = True
                if cut == "rotate":
                    print("before-fence", flush=True)
                    require(sys.stdin.readline() == "resume\n", "resume writer")
            result = super().execute(sql, *values)
            if self.writing and sql.startswith(cut):
                os._exit(CRASH)
            return result

    sqlite3.connect = lambda *a, **kw: original(*a, **kw, factory=Connection)
    sys.argv = [script, *args]
    run_path(script, run_name="__main__")
    raise RuntimeError("write returned before the interruption")


def interrupt(p, cut):
    cmd = [sys.executable, "-IB", Path(__file__).resolve(), "inject", cut, p.scripts / "adopt.py",
           *p.args("publish", "single")]
    with subprocess.Popen(cmd, cwd=p.root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          stdin=subprocess.PIPE) as child:
        try:
            if cut == "rotate":
                with selectors.DefaultSelector() as events:
                    events.register(child.stdout, selectors.EVENT_READ)
                    require(events.select(timeout=420) and child.stdout.readline() == "before-fence\n", cut)
                p.assign("same-worker-again")
                out, err = child.communicate("resume\n", timeout=60)
                require(child.returncode == 2 and "stale session token" in err and not out, f"{cut} {out} {err}")
            else:
                out, err = child.communicate(timeout=480)
                require(child.returncode == CRASH and not out and not err, f"{cut} {out} {err}")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()


MODEL = """
open NyeStack.ProjectUse NyeStack.EngineRead
def verdict (stale expired revoked sealed denied occupied : Bool) : Bool :=
  let r : Row := ⟨0,0,0,true,[]⟩
  let scope : Scope := ⟨0,0,0,0,0,0,0,0,0⟩
  let b : Binding := ⟨⟨scope,r⟩,0,0,0,0⟩
  let g : Grant := ⟨0,0,0,0,0,0⟩
  let c : Context := ⟨g,b,!denied && !expired,!revoked,occupied,⟨[],[r]⟩⟩
  let use := { b with chosen := ⟨{ scope with acquisition := if sealed then 1 else 0 },r⟩ }
  let i : Intent := ⟨0,{ g with lease := if stale then 1 else 0 },use⟩
  match (step c i []).1 with
  | .committed => true
  | _ => false
"""


def model(p, cases):
    lines = [MODEL]
    for i in range(0, len(cases), 16):
        rows = ["verdict " + " ".join(str(v).lower() for v in c) for c in cases[i:i+16]]
        lines.append('#eval IO.println ("FENCE " ++ toString [' + ", ".join(rows) + "])")
    with TemporaryDirectory() as d:
        env = dict(os.environ, LEAN_PATH=d)
        for unit in ("EngineRead", "EngineTrace", "ProjectUse"):
            name = unit + ".lean"
            (Path(d) / name).write_bytes((p.scripts.parent / "references" / name).read_bytes())
            subprocess.run([p.lean, "-DwarningAsError=true", "-o", unit + ".olean", name], cwd=d, env=env,
                           check=True, timeout=120)
        checked = subprocess.run([p.lean, "-DwarningAsError=true", "--stdin"], input="import ProjectUse\n" +
                                 "\n".join(lines) + "\n", cwd=d, env=env, text=True, timeout=120, capture_output=True)
    require(checked.returncode == 0, checked.stdout[-1200:] + checked.stderr[-500:])
    values = [v for line in checked.stdout.splitlines() if line.startswith("FENCE ") for v in json.loads(line[6:])]
    require(len(values) == len(cases) and sum(values) == 1 and values[0], "complete grant oracle")
    return values


def compare(p, prior, row):
    transition = run_path(str(p.scripts / "project_events.py"))["transition"]
    cases = list(product((False, True), repeat=6))
    for flags, expected in zip(cases, model(p, cases)):
        slots, record = deepcopy(prior.slots), deepcopy(row)
        slot = slots["result"]
        stale, expired, revoked, changed, denied, occupied = flags
        if stale:
            record["lease"] = "f" * 64
        if expired:
            record["time"] = slot["expires"]
        withdrawn = {"evidence:" + p.second: "local revocation"} if revoked else {}
        if changed:
            record["applications"][p.file]["acquisition"] = "f" * 64
        if denied:
            slot["phase"] = "retired"
        if occupied:
            slot["phase"] = "published"
        before, publications = deepcopy(slots), {}
        try:
            transition(slots, set(), publications, identity("project", record), record, prior.policy_id,
                       prior.evidence, withdrawn)
        except ValueError:
            require(not expected and slots == before and not publications, f"refused schedule {flags}")
        else:
            require(expected and slot["phase"] == "published" and publications == {"single": record},
                    f"committed schedule {flags}")
    return len(cases)


def tamper(p, prior, row):
    trials = []
    for field in ("acquisition", "head", "consumer", "derivation", "evidence", "request", "adapter", "goal",
                  "origin", "version", "epoch", "affirmative", "needs", "artifact", "policy", "environment"):
        candidate = deepcopy(row)
        application = candidate["applications"][p.file]
        replacements = {"needs": ["v0", "v1"], "version": "v1", "origin": "v0",
                        "epoch": True, "affirmative": False}
        application[field] = replacements.get(field, "a" * 64)
        trials.append((field, candidate, True))
    old = dict(row, version=1)
    del old["applications"]
    trials.extend([("version", old, True), ("incomplete", dict(row, applications={}), True),
                   ("foreign", dict(row, support=[p.original, p.second]), True), ("direct", row, False)])
    for name, alteration, verify in trials:
        try:
            prior.append("project", alteration, (lambda: None) if verify else None)
        except ValueError as exc:
            require("stale session token" not in str(exc), f"{name}: mutation escaped event validation")
        else:
            raise ValueError(f"{name}: unapproved direct entry. Check reconstruction and try again.")
    return len(trials)


def check(p):
    p.enroll(p.sample("original", 2))
    p.assign("initial-worker")
    stolen = p.lease
    interrupt(p, "rotate")
    require(p.lease != stolen and not p.publications(), "replacement refused stale writer")
    prior = run_path(str(p.scripts / "knowledge_store.py"))["Ledger"](p.store)
    before = prior.token
    for cut in ("INSERT INTO events", "UPDATE session SET"):
        interrupt(p, cut)
        require(p.invoke("status")["token"] == before and not p.publications(), cut)
        require(p.invoke("lookup", "single")["outcome"] == "absent", cut)
    interrupt(p, "COMMIT")
    require(p.invoke("status")["token"] != before, "durable tip")
    rows = p.publications()
    require(len(rows) == 1, "exactly one committed write")
    row = rows[0]["record"]
    known = p.invoke("lookup", "single")
    require(known["outcome"] == "known" and known["publication"] == identity("project", row), "lost reply")
    require(p.invoke("lookup", "single") == known, "duplicate acknowledgement")
    p.selection[p.file] = p.original
    require(p.invoke("lookup", "single")["outcome"] == "conflict", "collision on operation")
    p.selection[p.file] = p.second
    require(p.read("single") == row["applications"][p.file], "restore and reread")
    counts = compare(p, prior, row), tamper(p, prior, row)
    require(p.publications() == rows and p.invoke("status")["token"] == known["token"], "no second effect")
    return dict(schedules=counts[0], bypass=counts[1], rollbacks=2, lost_reply=1, stale_writer=1, effects=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--skills", type=Path, default=ROOT / "skills")
    args = parser.parse_args()
    with TemporaryDirectory() as d:
        print(json.dumps(check(Project(Path(d).resolve(), args.skills.resolve(), args.lean)), sort_keys=True))


if __name__ == "__main__":
    child() if sys.argv[1:2] == ["inject"] else main()
