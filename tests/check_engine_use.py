"""Exercise a pinned project application through the controller and independent SQLite reads."""

import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[1]
FRAMES = run_path(str(ROOT / "tests/check_engine_read.py"))
EXAMPLE = FRAMES["Example"]


def require(ok, field):
    if not ok:
        raise ValueError(f"{field}: expected project replay outcome missing. Inspect the stored event and rerun.")


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def digest(obj):
    return sha256(encode(obj)).hexdigest()


def identity(tag, data):
    return digest(["nyestack", 1, tag, data])


def freeze(path, obj):
    path.write_bytes(encode(obj))
    return digest(obj)


class Project:
    """An independent Git recipient. All owner approvals are synthetic and local to this fixture."""

    def __init__(self, root, skills, lean, *, engine_lean=None, uniform=False, endpoint=None):
        self.root = root.resolve()
        self.repo = self.root / "recipient"
        self.store = self.root / "ledger"
        self.inputs = self.root / "inputs"
        self.skills = skills
        self.scripts = skills / "engineering-mode/scripts"
        self.lean, self.reader = lean, engine_lean or lean
        self.repo.mkdir()
        self.inputs.mkdir()
        self.git("init", "-q")
        self.call("adopt", "apply", "--root", self.repo)
        base = self.commit()
        name = "Continuation" if uniform else "Endpoint"
        self.form = "uniform" if uniform else "exact"
        self.file = name + ".lean"
        self.artifact = self.repo / self.file
        path = "examples/verification/engine/" + self.file
        targets = run_path(str(self.scripts / "formal.py"))["disk_registry"]()[0]
        if endpoint is None:
            source, target = (ROOT / path).read_bytes(), targets["modules"][path]
        else:
            path = self.file
            source, target = endpoint
        self.artifact.write_bytes(source)
        self.tip = self.commit()
        expected = freeze(root / "target", target)
        declaration = name + ".transfer"
        claim = dict(kind="theorem", discipline="logic", statement="Apply the exact signed premise via " + declaration,
                     subject_sha256=identity("lean-target", [targets["lean"], declaration, target]),
                     context_sha256=digest([self.tip, path]), scope="Only the registered Lean continuation",
                     variables=["formal input"], units="proposition", assumptions=["explicit input proof"])
        route = dict(method="lean", issuer="controller", needs={}, pins={"target": expected},
                     params={"declaration": declaration})
        policy = dict(version=1, project="consumer", reviewers={}, conflicts=[],
                      goals={"application": dict(claim=claim, routes={"direct": route})})
        pin = freeze(root / "policy", policy)
        response = self.call("knowledge", "init", "--store", self.store, "--policy", root / "policy",
                             "--expect-policy", pin)
        self.token, self.policy = response["token"], response["policy"]
        self.original = self.admit("first")
        self.second = self.admit("second")
        self.binding = self.call("outputs", "propose", "--store", self.store, "--expect-policy", self.policy,
                                 "--skill", "verify-contracts", "--evidence", self.second,
                                 "--purpose", "premise")["binding"]
        self.plan = dict(version=2, destination="result", project="consumer", mode="enforced", priority="ordinary",
                         policy=self.policy, generation=0, base=base, candidate=self.tip,
                         outputs={self.file: self.binding})
        self.worker = "first-worker"
        self.selection = {self.file: self.second}
        self.events = []

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                                        "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                                        *args], cwd=self.repo, text=True, timeout=20).strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fixture")
        return self.git("rev-parse", "HEAD")

    def call(self, script, *args, error=None):
        result = subprocess.run([sys.executable, "-IB", self.scripts / (script + ".py"), *args], cwd=self.root,
                                capture_output=True, timeout=480, text=True)
        expected = 0 if error is None else 2
        require(result.returncode == expected and "Traceback" not in result.stderr,
                f"{script} {args[:2]} exit {result.returncode}, {result.stderr[-550:]}")
        if error:
            require(error in result.stderr and not result.stdout, f"{error}, got {result.stderr[-350:]}")
            return None
        return json.loads(result.stdout) if result.stdout.startswith("{") else result.stdout

    def admit(self, name):
        result = self.call("knowledge", "admit", "--store", self.store, "--expect", self.token,
                           "--task", "receiver", "--run", name, "--goal", "application", "--route", "direct",
                           "--file", f"source={self.artifact}", "--file", f"target={self.root / 'target'}",
                           "--lean", self.lean, "--trusted-local")
        self.token = result["token"]
        return result["evidence"]

    def enroll(self, sample, evidence=None, *, probe=True):
        plan, path = self.plan, self.file
        plan["generation"] += 1
        selected = evidence or self.second
        fields = {k: plan[k] for k in ("project", "destination", "base", "candidate", "generation", "policy")}
        sample.policy.update(consumer=identity("engine-consumer-1", [fields, path, self.binding, selected, self.form]),
                             purpose=identity("engine-purpose-1", self.binding["purpose"]))
        sample.stage()
        self.home = self.inputs / digest(sample.policy)
        sample.root.rename(self.home)
        plan["applications"] = {path: dict(form=self.form, evidence=selected, policy=self.home.name, seal=None)}
        plan["mode"] = "shadow"
        if probe:
            checked = self.invoke("check")
            seal = identity("engine-application-1", checked["applications"][path])
            require(seal == checked["seals"][path], "owner seal")
        else:
            seal = digest("invalid application")
        plan["mode"] = "enforced"
        plan["applications"][path]["seal"] = seal
        self.active = self.invoke("activate")["active"]

    def sample(self, stage, choice):
        return EXAMPLE(self.root / "staging", self.skills, self.reader, stage, choice)

    def assign(self, attempt):
        self.attempt = attempt
        self.lease = self.invoke("assign")["lease"]

    def args(self, action, op=None):
        flags = ["project", action, "--store", self.store]
        if action != "status":
            flags.extend(["--expect", self.token])
        if action not in ("status", "retire", "lookup"):
            path = self.root / "plan"
            flags.extend(["--plan", path, "--expect-plan", freeze(path, self.plan), "--root", self.repo,
                          "--lean", self.lean, "--engine-lean", self.reader, "--engine-inputs", self.inputs,
                          "--trusted-local"])
        if action in ("lookup", "check", "publish"):
            path = self.root / "selection"
            flags.extend(["--selection", path, "--expect-selection", freeze(path, self.selection)])
        if action in ("assign", "publish", "read", "retire", "lookup"):
            flags.extend(["--active", self.active])
        if action in ("assign", "publish", "lookup"):
            flags.extend(["--worker", self.worker, "--attempt", self.attempt])
        if action in ("publish", "lookup"):
            flags.extend(["--lease", self.lease])
        if action in ("publish", "read", "lookup"):
            flags.extend(["--operation", op])
        if action in ("retire", "lookup"):
            flags.extend(["--destination", "result"])
        if action == "retire":
            flags.extend(["--reason", "withdrawn grant"])
        if action == "assign":
            flags.extend(["--expires", str(int(time.time()) + 1800)])
        return flags

    def invoke(self, action, op=None, error=None):
        result = self.call("adopt", *self.args(action, op), error=error)
        if result:
            self.token = result["token"]
        self.events.append([action, op, error or "accepted"])
        return result

    def publications(self):
        with sqlite3.connect((self.store / "history.db").as_uri() + "?mode=ro", uri=True) as db:
            events = [json.loads(row[0]) for row in db.execute("SELECT body FROM events ORDER BY position")]
        return [r for r in events if r["type"] == "project" and r["record"]["action"] == "publish"]

    def publish(self, op):
        before = len(self.publications())
        ack = self.invoke("publish", op)
        events = self.publications()
        last = events[-1]
        require(len(events) == before + 1 and ack["publication"] == last["id"] ==
                identity("project", last["record"]), "authoritative publication count and ID")
        row = last["record"]
        require(row["selection"] == self.selection and row["applications"] == ack["applications"] and
                row["artifacts"][self.file] == sha256(self.artifact.read_bytes()).hexdigest() and
                row["lease"] == self.lease and row["active"] == self.active, "committed application")
        return row["applications"][self.file]

    def read(self, op):
        fresh = self.invoke("read", op)
        require(base64.b64decode(fresh["data_base64"][self.file]) == self.artifact.read_bytes(), "fresh read")
        return fresh["applications"][self.file]


def run(p):
    source = p.sample("original", 2)
    p.enroll(source)
    p.assign("first")
    p.selection[p.file] = p.original
    p.invoke("publish", "first", error="exact approved evidence")
    p.selection[p.file] = p.second
    original = p.publish("first")
    require(original["needs"] == ["v0", "v1", "v0"] and p.read("first") == original, "ordered uses")
    require(p.invoke("lookup", "first")["outcome"] == "known", "lost reply")
    p.selection[p.file] = p.original
    require(p.invoke("lookup", "first")["outcome"] == "conflict", "changed payload")
    p.selection[p.file] = p.second
    old = p.home / "snapshot/journal"
    saved = old.read_bytes()
    old.write_bytes(saved[:-1])
    p.invoke("read", "first", error="journal")
    trace = list(source.events)
    verify = next(i for i, item in enumerate(trace) if item["op"] == "verify")
    trace[verify] = dict(trace[verify], file="wave1")
    sibling = FRAMES["chain"](trace)[0]
    require(len(saved) == len(sibling) and saved != sibling, "same cursor on a distinct branch")
    old.write_bytes(sibling)
    p.invoke("read", "first", error="journal.head")
    trace = list(source.events)
    trace.insert(verify, dict(op="skip", request=digest(trace[0]["q"])))
    old.write_bytes(FRAMES["chain"](trace)[0])
    p.invoke("read", "first", error="journal.head")
    old.write_bytes(saved)
    require(p.read("first") == original, "cold recovery after replacing a mismatching prefix")
    previous = (p.active, p.lease)
    p.enroll(p.sample("withdrawn", 2), probe=False)
    current = p.active
    p.active, p.lease = previous
    p.invoke("publish", "obsolete", error="active enforced plan")
    p.active = current
    p.assign("withdrawn")
    p.invoke("publish", "stale", error="intent.version")
    require(p.invoke("lookup", "stale")["outcome"] == "absent", "stale selection")
    p.enroll(p.sample("withdrawn", 3), probe=False)
    p.assign("unrelated")
    p.invoke("publish", "wrong", error="Applied")
    p.enroll(p.sample("final", 5))
    p.assign("replaced")
    replaced = (p.attempt, p.lease)
    p.assign("fresh")
    fresh = (p.attempt, p.lease)
    p.attempt, p.lease = replaced
    p.invoke("publish", "replaced", error="replaced or expired")
    p.attempt, p.lease = fresh
    restored = p.publish("restored")
    require(original["goal"] == restored["goal"] and original["derivation"] != restored["derivation"]
            and restored["needs"] == ["v4", "v1", "v4"] and restored["origin"] == "v2", "reissued")
    require(p.read("restored") == restored, "cold replay")
    result = p.invoke("status")
    require(result["applications"]["first"]["retired"] and not result["applications"]["restored"]["retired"],
            "reopened consumer")
    revoked = p.call("knowledge", "withdraw", "--store", p.store, "--expect", p.token,
                     "--selector", "evidence:" + p.second, "--reason", "withdraw selected local proof")
    p.token = revoked["token"]
    require(revoked["publications"] == {"first": "result", "restored": "result"} and
            p.original in revoked["alternatives"]["application"], "exact impact with alternate proof")
    p.invoke("read", "restored", error="withdrawn support")
    affected = p.invoke("status")["applications"]
    require(all(p.second in affected[name]["open_support"] for name in ("first", "restored")),
            "reopen exactly the affected local uses")
    p.selection[p.file] = p.original
    p.invoke("check", error="exact approved evidence")
    p.invoke("retire")
    p.invoke("read", "restored", error="active enforced plan")
    older = dict(p.plan)
    del p.plan["applications"]
    p.plan.update(version=1, generation=p.plan["generation"] + 1)
    p.invoke("activate", error="preserve Engine requirements")
    p.plan = older
    require(len(p.publications()) == 2, "unmatched operations")
    return dict(publications=2, events=p.events, authority="private example only")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--engine-lean", type=Path)
    parser.add_argument("--skills", type=Path, default=ROOT / "skills")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        result = run(Project(Path(tmp).resolve(), args.skills.resolve(), args.lean, engine_lean=args.engine_lean))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
