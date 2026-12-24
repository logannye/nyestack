"""Public synthetic exercise for the pinned, read-only Engine boundary."""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
READER = "engineering-mode/scripts/engine_read.py"
INDEX = "engineering-mode/references/capability-index.json"
GOALS = ["∀ n : Nat, n + 0 = n", "∀ n : Nat, n + 0 + 0 + 0 = n", "(0 = 1)"]
QUESTIONS = [["identity", 1], ["identity", 3], ["zero-equals-one"]]


def code(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def key(obj):
    return digest(code(obj))


def ensure(condition, field):
    if not condition:
        raise ValueError(f"{field}: reader contract mismatch. Recheck the synthetic checkpoint and run this test again.")


def cli(skills, *args, success=True, tmp=None):
    proc = subprocess.run([sys.executable, "-IB", skills / READER, *args],
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=380,
                          env=None if tmp is None else dict(os.environ, TMPDIR=str(tmp)))
    ensure(proc.returncode == (0 if success else 2) and not (proc.stderr if success else proc.stdout),
           (args[0], proc.returncode, proc.stderr[:240]))
    return json.loads(proc.stdout if success else proc.stderr)


def startup(skills):
    expected = digest((ROOT / "skills" / INDEX).read_bytes())
    observed = cli(skills, "describe")
    compared = cli(ROOT / "skills", "describe", "--skills", skills)
    ensure(observed == compared and observed["state"] == "available" and observed["provider"] == expected,
           "installed release")
    ensure(observed["read_only"] and not observed["changed"] and len(observed["codecs"]) == 3,
           "installed features")
    return expected


def theorem(name, claim, term):
    return f"theorem {name} : {claim} := {term}\n"


def proof(rows, invalid):
    source = "namespace Round\n"
    for r in rows:
        claim = GOALS[QUESTIONS.index(r["q"])]
        if not r["yes"]:
            claim = "¬ " + claim
            term = "fun h => Nat.noConfusion h"
        elif r["needs"]:
            a, b, c = r["needs"]
            term = f"fun n => Eq.trans ({a} (n+0+0)) (Eq.trans ({b} (n+0)) ({c} n))"
        else:
            term = "fun _ => rfl"
        if invalid and r["id"] == "v1":
            term = "fun _ => False.elim (by decide)"
        source += theorem(r["id"], claim, term)
    source += "".join("#print axioms " + r["id"] + "\n" for r in rows) + "end Round\n"
    output = "".join(f"'Round.{r['id']}' does not depend on any axioms\n" for r in rows)
    return source, output


def history(stage="final", invalid=False):
    events = [dict(op="ask", wave=0, q=q, request=key([0, q])) for q in QUESTIONS]
    rows = []

    def row(i, q, needs=None, origin=None):
        return dict(id=f"v{i}", q=QUESTIONS[q], yes=q != 2, how="compose" if needs else "direct",
                    data=[], needs=needs or [], origin=origin or f"v{i}")

    def batch(label, extra):
        rows.extend(extra)
        s, out = proof(rows, invalid)
        events.append(dict(op="verify", file=label, source=key(s), output=key(out), cost=len(s.encode()) + len(out)))
        events.extend(dict(op="prove", row=r) for r in extra)

    def point(label, live, answered):
        events.append(dict(op="point", stage=label, live=live,
                           answers=["proved", "proved" if answered else "open", "refuted"]))

    batch("wave0", [row(0, 0), row(1, 0), row(2, 1, ["v0", "v1", "v0"]), row(3, 2)])
    point("0", ["v0", "v1", "v2", "v3"], True)
    if stage != "original":
        events.append(dict(op="withdraw", name="v0"))
        point("withdrawn", ["v1", "v3"], False)
    if stage == "final":
        batch("newroot", [row(4, 0)])
        point("reissued", ["v1", "v3", "v4"], False)
        batch("restore5", [row(5, 1, ["v4", "v1", "v4"], "v2")])
        point("final", ["v1", "v3", "v4", "v5"], True)
        batch("cold", [])
    return events, rows, proof(rows, invalid)[0]


def chain(events):
    head = "0" * 64
    lines = []
    for e in events:
        head = key([head, e])
        lines.append(code([head, e]) + b"\n")
    return b"".join(lines), head


class Example:
    """The deliberately public example is its own fixture authority. Live authority stays external."""

    def __init__(self, root, skills, lean, stage="final", choice=5, invalid=False):
        self.root, self.skills, self.lean = root, skills, lean
        self.view, self.trusted = root / "snapshot", root / "reviewed"
        self.view.mkdir(parents=True)
        self.trusted.mkdir()
        self.events, rows, source = history(stage, invalid)
        self.packet = code(dict(arm="demo", waves=[QUESTIONS], budget=1000000)) + b"\n"
        self.raw, head = chain(self.events)
        self.source = source.encode()
        q = rows[choice]["q"]
        self.intent = dict(external=key("demo-request"), request=key([0, q]), question=key(q),
                           goal=digest(GOALS[QUESTIONS.index(q)].encode()), yes=choice != 3, version=f"v{choice}",
                           origin="v2" if choice == 5 else f"v{choice}", needs={
                               2: ["v0", "v1", "v0"], 5: ["v4", "v1", "v4"]}.get(choice, []))
        self.policy = dict(schema="nyestack.engine-read/1", codec="lean-journal/1",
                           provider=digest((skills / INDEX).read_bytes()), engine=key("public-round"),
                           run=key("run-one"), consumer=key("consumer"), purpose=key("check"), epoch=3,
                           acquisition=digest(self.packet), head=head, allow=True, intent=key(self.intent),
                           environment=dict(proof=digest(self.source), imports={}, tools={
                               n: digest(lean.with_name(n).read_bytes()) for n in ("lean", "leanchecker")}))
        self.stage()

    def stage(self):
        for path, data in [(self.view / "journal", self.raw), (self.view / "packet.json", self.packet),
                           (self.trusted / "Proof.lean", self.source), (self.root / "policy.json", code(self.policy)),
                           (self.root / "intent.json", code(self.intent))]:
            path.write_bytes(data)

    def run(self, field=None, expected_pin=None, scratch=None):
        args = ["read", "--policy", self.root / "policy.json", "--pin", expected_pin or key(self.policy),
                "--intent", self.root / "intent.json", "--trusted", self.trusted,
                "--snapshot", self.view, "--lean", self.lean]
        before = contents(self.root)
        result = cli(self.skills, *args, success=field is None, tmp=scratch)
        ensure(before == contents(self.root), "modified inputs")
        if field:
            ensure(result.get("state") == "refused" and result.get("field") == field, (field, result))
            return result
        evidence = result.get("evidence", {})
        ensure(result.get("state") == "checked-at-cut" and result.get("authority") == "none"
               and result.get("policy") == key(self.policy) and result["head"] == self.policy["head"]
               and result["intent"] == key(self.intent) and result["request"] == self.intent["request"]
               and evidence["kind"] == "lean-proposition" and evidence["axioms"] == []
               and evidence["goal"] == self.intent["goal"] and evidence["affirmative"] is self.intent["yes"]
               and evidence["premises"] == key(self.intent["needs"]) and evidence["journal"] == digest(self.raw)
               and self.source[:20] not in code(result) and b"identity" not in code(result), "checked receipt")
        return result


def contents(root):
    return {str(p.relative_to(root)): (str(p.readlink()) if p.is_symlink() else digest(p.read_bytes()))
            for p in root.rglob("*") if p.is_symlink() or p.is_file()}


def challenges(sample):
    policy = copy.deepcopy(sample.policy)
    intent = copy.deepcopy(sample.intent)
    sample.run("TMPDIR", scratch=sample.view)
    sample.intent = dict(external=key("frame"), request=key("request"), fragment=key("fragment"),
                         library=1, generation=0, slot=1)
    sample.policy = dict(policy, codec="proof-files/1", intent=key(sample.intent),
                         environment=dict(file_client=key("unknown"),
                                          sources=cli(sample.skills, "describe")["file_sources"]))
    sample.stage()
    sample.run("environment.file_client")
    sample.intent = intent
    for name, value, field in [
        ("allow", False, "policy.allow"), ("allow", 1, "policy.allow"), ("codec", "survey", "policy.codec"),
        ("provider", key("partial"), "policy.provider"), ("acquisition", key("other"), "packet"),
        ("head", key("other"), "journal.head"), ("epoch", True, "policy.epoch"),
    ]:
        sample.policy = dict(policy, **{name: value})
        sample.stage()
        sample.run(field)
    sample.policy = dict(policy, epoch=4)
    sample.stage()
    sample.run("policy", key(policy))
    sample.policy = copy.deepcopy(policy)
    for name, value, field in [
        ("question", key("other"), "intent.selection"), ("goal", key("other"), "intent.goal"),
        ("request", key("other"), "intent.selection"), ("yes", False, "intent.selection"),
        ("origin", "v1", "intent.selection"), ("version", "v2", "intent.version"),
        ("needs", ["v4", "v4", "v1"], "intent.selection"), ("needs", ["v4", "v1"], "intent.selection"),
    ]:
        sample.intent = dict(intent, **{name: value})
        sample.policy["intent"] = key(sample.intent)
        sample.stage()
        sample.run(field)
    sample.intent, sample.policy = intent, copy.deepcopy(policy)
    sample.policy["environment"]["tools"]["lean"] = key("foreign")
    sample.stage()
    sample.run("environment.tools")
    sample.policy = copy.deepcopy(policy)
    sample.stage()
    (sample.trusted / "Proof.lean").write_bytes(sample.source + b"\n")
    sample.run("Proof.lean")
    sample.stage()
    path = sample.view / "journal"
    path.write_bytes(sample.raw[:-1])
    sample.run(f"journal:{len(sample.events)}")
    path.unlink()
    path.symlink_to(sample.root / "intent.json")
    sample.run("journal")
    path.unlink()
    sample.stage()
    raw = b'{"epoch":2,' + code(policy)[1:]
    (sample.root / "policy.json").write_bytes(raw)
    sample.run("policy", digest(raw))
    for op, change, suffix in [
        ("point", {"live": ["v2"]}, ".live"), ("verify", {"output": key("fake")}, ""),
        ("ask", {"wave": False}, ".wave"), ("prove", {"op": "measurement"}, ".op"),
        ("withdraw", {"name": "v9"}, ""), ("verify", {"file": "../x"}, ""),
    ]:
        trace = copy.deepcopy(sample.events)
        n = next(i for i, e in enumerate(trace) if e["op"] == op)
        trace[n].update(change)
        sample.raw, sample.policy["head"] = chain(trace)
        sample.stage()
        sample.run(f"journal:{n+1}{suffix}")
    sample.raw, sample.policy = chain(sample.events)[0], policy
    sample.stage()


def check(skills, lean, root):
    old = Example(root / "original", skills, lean, "original", 2).run()
    Example(root / "stale", skills, lean, "withdrawn", 2).run("intent.version")
    other = Example(root / "survivor", skills, lean, "withdrawn", 1).run()
    negative = Example(root / "negative", skills, lean, "withdrawn", 3).run()
    example = Example(root / "fresh", skills, lean)
    first = example.run()
    challenges(example)
    ensure(first == example.run(), "cold replay")
    ensure(len({r["head"] for r in (old, other, first)}) == 3 and
           other["head"] == negative["head"] and old["evidence"]["goal"] == first["evidence"]["goal"]
           and old["evidence"]["derivation"] != first["evidence"]["derivation"], "withdrawal and reissue")
    Example(root / "forged", skills, lean, invalid=True).run("Checked")
    copy_root = root / "partial"
    shutil.copytree(skills / "engineering-mode", copy_root / "engineering-mode")
    module = copy_root / "engineering-mode/references/EngineTrace.lean"
    original = module.read_bytes()
    module.write_bytes(original + b"\n")
    ensure(cli(skills, "describe", "--skills", copy_root)["state"] == "unavailable", "changed verifier")
    module.write_bytes(original)
    (copy_root / "engineering-mode/references/EngineRead.lean").unlink()
    ensure(cli(skills, "describe", "--skills", copy_root)["state"] == "unavailable", "partial install")
    return first


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=Path, default=ROOT / "skills")
    parser.add_argument("--lean", type=Path)
    parser.add_argument("--example", type=Path, help="Create a fresh, public example directory after the checks.")
    args = parser.parse_args()
    release = startup(args.skills)
    if not args.lean:
        ensure(not args.example, "provide --lean for a checked example")
        print(f"Provider inventory only, {release}")
        return
    lean = args.lean.resolve(strict=True)
    with TemporaryDirectory() as tmp:
        receipt = check(args.skills, lean, Path(tmp).resolve())
    if args.example:
        args.example.mkdir()
        ensure(Example(args.example.resolve(), args.skills, lean).run() == receipt, "saved example")
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
