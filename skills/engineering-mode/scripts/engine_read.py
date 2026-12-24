"""Inspect a NyeStack provider or check one formal answer at an independently pinned Engine cut."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import (Inputs, LIMITS, MIB, Refusal, Replay, TOOLCHAINS, decode, exact, key, natural,
                       pin, regular, require, sha, tools)
from engine_journal import AXIOM, Book, Proof, sequence, version

SKILLS = Path(__file__).resolve().parents[2]
SCHEMA = "nyestack.engine-read/1"
JOURNAL = "lean-journal/1"
FRAMES = ("proof-files/1", "proof-bytes/1")
INDEX = "engineering-mode/references/capability-index.json"
CORE = "engineering-mode/references/EngineRead.lean"
TRACE = "engineering-mode/references/EngineTrace.lean"
ASSETS = (CORE, TRACE, "engineering-mode/references/formal-targets.json", "engineering-mode/references/assurance.json",
          *(f"engineering-mode/scripts/{n}.py" for n in ("engine_read", "engine_io", "engine_journal", "assurance")))
# Exact source manifest and qualified native builds of the file-calculus checker.
FILE_SOURCES = "d5f688741af86bb67a7cfbab7cf476a7b85c69843db8f8e1e3136d85a58dc681"
FILE_CLIENTS = {
    "ce834b5e113178cee3c94a98261862cc057936dc8245114fa4ca2c7b08a18564": "4.37.1 macOS arm64",
}


def provider(root):
    """Inspect an installation as data. Never import another provider's scripts."""
    # Native clients may link the entire package. Resolve this one installation
    # boundary, then require physical resources underneath it.
    package = (root / "engineering-mode").resolve(strict=True)
    root = package.parent
    require(package.name == "engineering-mode", "provider", "Select the canonical controller package.")
    index = regular(root / INDEX, 4 * MIB, "provider.index")
    release = sha(index)
    obj = decode(index, "provider.index")
    expected = obj.get("resources") if type(obj) is dict else None
    require(type(expected) is dict and len(expected) <= 8192 and
            type(obj.get("version")) is int and obj["version"] == 1, "provider.index",
            "Restore a supported capability index.")
    trusted = regular(SKILLS / INDEX, 4 * MIB, "reader.index")
    bad = []
    observed = {}
    for name in ASSETS:
        try:
            observed[name] = sha(regular(root / name, 8 * MIB, "provider.asset"))
        except Refusal:
            observed[name] = None
        if not observed[name] or expected.get("skills/" + name) != observed[name]:
            bad.append(name)
    if index == trusted:
        for path, digest in expected.items():
            if path.startswith("skills/engineering-mode/") and path[7:] not in observed:
                try:
                    if sha(regular(root / path[7:], 8 * MIB, "provider.resource")) == digest:
                        continue
                except Refusal:
                    pass
                bad.append(path[7:])
    ready = index == trusted and not bad
    return dict(schema=SCHEMA, provider=release, location=sha(os.fsencode(package)),
                assets=observed, state="available" if ready else "unavailable",
                changed=sorted(bad), matches_reader=index == trusted, read_only=True,
                codecs=[JOURNAL, *FRAMES] if ready else [], limits=LIMITS,
                toolchains=TOOLCHAINS, file_sources=FILE_SOURCES, file_clients=FILE_CLIENTS,
                features=["signed-proposition", "withdrawal", "restart", "exact-version"] if ready else [])


def describe(args):
    result = provider(args.skills)
    if args.policy:
        result["policy"] = sha(regular(args.policy, LIMITS["policy"], "policy"))
    if args.lean:
        result["tools"] = tools(args.lean, Inputs())
    if args.trusted:
        result["verifier"] = {
            name: sha(regular(args.trusted / name, limit, "trusted." + name))
            for name, limit in (("FileClient", 64 * MIB), ("Proof.lean", LIMITS["proof"]))
            if (args.trusted / name).exists()
        }
    return result


def authorize(args, inputs, status):
    require(status["state"] == "available", "provider",
            "Inspect the active skills with describe and restore the complete approved release.")
    pin(args.pin, "pin")
    raw = inputs.read(args.policy, LIMITS["policy"], "policy", args.pin)
    policy = decode(raw, "policy")
    exact(policy, "schema provider engine run head acquisition consumer purpose epoch allow codec intent environment",
          "policy")
    require(policy["schema"] == SCHEMA and policy["codec"] in (JOURNAL, *FRAMES), "policy.codec",
            "Select a supported read-only version from describe.")
    require(policy["allow"] is True, "policy.allow", "Obtain an active receiver read grant.")
    natural(policy["epoch"], "policy.epoch")
    for field in ("provider", "engine", "run", "head", "acquisition", "consumer", "purpose", "intent"):
        pin(policy[field], "policy." + field)
    require(status["provider"] == policy["provider"], "policy.provider",
            "Use the independently approved provider release.")
    intent = decode(inputs.read(args.intent, LIMITS["policy"], "intent", policy["intent"]), "intent")
    require(type(intent) is dict, "intent", "Supply the independently chosen request.")
    for field in ("external", "request"):
        pin(intent.get(field), "intent." + field)
    return policy, intent


def frames(args, files, policy, intent, replay):
    """The existing formal receiver checks the full request and fragment against the cold history."""
    env = policy["environment"]
    exact(env, "file_client sources", "environment")
    pin(env["file_client"], "environment.file_client")
    require(env["sources"] == FILE_SOURCES, "environment.sources",
            "Select the independently qualified file receiver build.")
    require(env["file_client"] in FILE_CLIENTS, "environment.file_client",
            "Use a qualified native checker from describe. Review other builds as a protected change.")
    exact(intent, "external request fragment library generation slot", "intent")
    pin(intent["fragment"], "intent.fragment")
    for field in ("library", "generation", "slot"):
        natural(intent[field], "intent." + field)
    require(intent["library"] == 1, "intent.library", "Select the enrolled version-one calculus.")
    files.read(args.snapshot / "acquisition", LIMITS["frame"], "acquisition", policy["acquisition"])
    inputs = {}
    for name in ("request", "fragment", "history"):
        expected = policy["head"] if name == "history" else intent[name]
        data = files.read(args.snapshot / name, LIMITS["frame"], name, expected)
        (replay.root / name).write_bytes(data)
        inputs[name] = len(data)
    small = policy["codec"] == FRAMES[1]
    if small:
        require(inputs["request"] + inputs["fragment"] <= LIMITS["byte_records"], "byte_records",
                "Select an independently authorized proof-files/1 export for large proofs.")
    binary = replay.root / "FileClient"
    binary.write_bytes(files.read(args.trusted / "FileClient", 64 * MIB, "FileClient", env["file_client"]))
    binary.chmod(0o500)
    command = [str(intent[k]) for k in ("library", "generation", "slot")]
    text = replay.invoke("FileClient", binary, "receive", *command)
    status = regular(replay.root / "result.status", 16, "FileClient.status")
    require(text == b"" and status == b"accepted", "FileClient.status",
            "Check the exact live library, generation, slot, request and proof fragment.")
    answer = regular(replay.root / "result.bin", LIMITS["frame"], "FileClient.answer")
    if small:
        count = inputs["request"] + inputs["fragment"] + len(answer)
        require(count <= min(LIMITS["byte_records"], LIMITS["byte_payload"]), "byte_records",
                "Keep the complete one-byte record in the enrolled profile.")
    return dict(kind="object-calculus", verifier=env["file_client"], answer=sha(answer),
                bytes=len(answer), derivation=intent["fragment"])


def environment(args, files, env, replay):
    exact(env, "tools imports proof", "environment")
    pin(env["proof"], "environment.proof")
    require(args.lean and tools(args.lean, files) == env["tools"], "environment.tools",
            "Supply the approved Lean and leanchecker executables.")
    imports = env["imports"]
    require(type(imports) is dict and len(imports) <= LIMITS["imports"], "environment.imports",
            "Approve the complete bounded set of compiled Lean imports.")
    total = 0
    for name, digest in imports.items():
        require(re.fullmatch(r"[A-Z][A-Za-z0-9_]{0,62}", name) and
                name not in {"EngineRead", "EngineTrace", "Checked", "Init", "Lean", "Std"}, "environment.imports",
                "Use unique simple module names outside reserved namespaces.")
        pin(digest, "environment.imports")
        filename = name + ".olean"
        data = files.read(args.trusted / filename, LIMITS["environment"] - total, "environment.imports", digest)
        total += len(data)
        (replay.root / filename).write_bytes(data)
    return files.read(args.trusted / "Proof.lean", LIMITS["proof"], "Proof.lean", env["proof"])


def numerals(names):
    return "[" + ",".join(str(version(n, "premise")) for n in names) + "]"


def row_term(r, question, goal):
    claim = key([question, goal])
    return (f'⟨{version(r["id"], "version")},{version(r["origin"], "origin")},'
            f'{int(claim, 16)},{str(r["yes"]).lower()},{numerals(r["needs"])}⟩')


def scope(p, request, provider_id):
    theory = key([p["engine"], p["environment"]["tools"], p["environment"]["imports"]])
    fields = [provider_id, theory, p["run"], p["head"],
              p["acquisition"], key([p["intent"], request]), p["consumer"], p["purpose"]]
    return "⟨" + ",".join(str(int(x, 16)) for x in fields) + "," + str(p["epoch"]) + "⟩"


def projection(book, render):
    """Encode every mathematical edit, including intermediate invalidations, for kernel reduction."""
    items = []
    revoked = []
    for op, name in reversed(book.edits):
        row = book.rows[name]
        if op == "restore":
            items.append(f'.restore {render(book.rows[row["origin"]])} {render(row)}')
        elif op == "withdraw":
            items.append(".withdraw " + render(row))
            revoked.append(row["origin"])
        else:
            require(op == "issue", "projection", "Check the journal edit vocabulary.")
            items.append(".issue " + render(row))
    types = []
    rules = []
    for n, r in book.rows.items():
        match = f'if k = {version(n, "version")} then '
        types.append(match + str(int(sha(book.types[n].encode()), 16)))
        rules.append(match + str(int(key([r["how"], r["data"]]), 16)))
    return (numerals(revoked), ",".join(items), " else ".join([*types, "0"]), " else ".join([*rules, "0"]))


def application(p, intent, book, provider_id):
    """Only numerals and a validated declaration name arise from journal data.
    The proposition is taken from the approved local module after exact independent selection.
    """
    name = intent["version"]
    r = book.rows[name]
    signed = book.claims[name]
    unsigned = signed if r["yes"] else signed[2:]
    require(sha(unsigned.encode()) == intent["goal"], "intent.goal",
            "Choose the exact independently formalized proposition in the approved theory.")
    actual = book.requests[key(r["q"])]
    wanted = dict(id=name, origin=intent["origin"], needs=intent["needs"], yes=intent["yes"])

    def render(x):
        text = book.claims[x["id"]]
        proposition = text if x["yes"] else text[2:]
        return row_term(x, key(x["q"]), sha(proposition.encode()))

    expected = row_term(wanted, intent["question"], intent["goal"])
    want = f'⟨{scope(p, intent["request"], p["provider"])},{expected}⟩'
    seen = f'⟨{scope(p, actual, provider_id)},{render(r)}⟩'
    rules = ",".join(render(x) for x in reversed(book.rows.values()))
    live = numerals(n for n in reversed(book.rows) if n in book.live)
    dead, edits, types, methods = projection(book, render)
    term = "q" + name if "q" + name in book.proof.blocks else name
    claim = int(key([intent["question"], intent["goal"]]), 16)
    extra = f"""
namespace NyeStack.LocalRead
open EngineRead
set_option maxHeartbeats 5000000
set_option maxRecDepth 4096
def want : Selection := {want}
def seen : Selection := {seen}
def granted : Bool := {str(p["allow"]).lower()}
def dead : List Nat := {dead}
def rows : List Row := [{rules}]
def profile : EngineRead.Profile := ⟨fun k => {types}, fun k => {methods}⟩
def edits : List Edit := [{edits}]
def state : EngineRead.State := ⟨dead, rows⟩
def meaning (k : Nat) : Prop := if k = {claim} then ({unsigned}) else False
theorem replayed : EngineRead.replay profile edits = some state := by decide
theorem rebuilt : live dead rows = {live} := by decide
theorem admitted : read want seen granted dead rows = true := by decide
theorem checked : EngineRead.History profile edits state ∧
    Eligible want seen granted dead rows ∧ Statement meaning want.row :=
  EngineRead.certify meaning replayed admitted Round.{term}
theorem answer : {signed} := checked.2.2
#print axioms replayed
#print axioms rebuilt
#print axioms admitted
#print axioms checked
#print axioms answer
end NyeStack.LocalRead
"""
    source, output = book.proof.render()
    output += "".join(AXIOM.format("NyeStack.LocalRead." + n)
                      for n in ("replayed", "rebuilt", "admitted", "checked", "answer"))
    return ("import EngineTrace\n" + source + extra).encode(), output.encode()


def journal(args, files, policy, intent, replay, status, consumer=None):
    exact(intent, "external request question goal yes version origin needs", "intent")
    for field in ("question", "goal"):
        pin(intent[field], "intent." + field)
    require(type(intent["yes"]) is bool, "intent.yes", "Select a proof or an explicit refutation.")
    for name in [intent["version"], intent["origin"], *sequence(intent["needs"], "intent.needs")]:
        version(name, "intent.version")
    packet = decode(files.read(args.snapshot / "packet.json", LIMITS["journal"], "packet",
                               policy["acquisition"]), "packet")
    require(type(packet) is dict, "packet", "Supply the exact release packet.")
    raw = files.read(args.snapshot / "journal", LIMITS["journal"], "journal")
    proof = environment(args, files, policy["environment"], replay)
    book = Book(packet, Proof(proof)).project(raw, policy["head"])
    name = intent["version"]
    require(name in book.live, "intent.version", "Select a live version explicitly at this checkpoint.")
    r = book.rows[name]
    require(intent["question"] == key(r["q"]) and book.requests[key(r["q"])] == intent["request"]
            and all(intent[k] == r[k] for k in ("origin", "needs", "yes")), "intent.selection",
            "Match the exact request, signed claim, origin and ordered premise versions.")
    source, output = application(policy, intent, book, status["provider"])
    core = files.read(SKILLS / CORE, MIB, "EngineRead.lean", status["assets"][CORE])
    trace = files.read(SKILLS / TRACE, MIB, "EngineTrace.lean", status["assets"][TRACE])
    toolchain = replay.version()
    replay.check("EngineRead", core, b"")
    replay.check("EngineTrace", trace, b"")
    certificate = replay.check("Checked", source, output)
    evidence = dict(kind="lean-proposition", goal=intent["goal"], affirmative=r["yes"],
                    derivation=key(r), premises=key(r["needs"]), journal=sha(raw),
                    application=certificate, toolchain=toolchain, verifier=key([sha(core), sha(trace)]), axioms=[])
    if consumer is not None:
        evidence["destination"] = consumer.check(replay, files, policy, intent)
    return evidence


def read(args, attempt, *, consumer=None):
    status = provider(SKILLS)
    attempt.update(provider=status["provider"], location=status["location"])
    files = Inputs()
    policy, intent = authorize(args, files, status)
    attempt.update(policy=args.pin, intent=policy["intent"], codec=policy["codec"])
    snapshot = args.snapshot.resolve(strict=True)
    trusted = args.trusted.resolve(strict=True)
    scratch = Path(os.environ.get("TMPDIR") or "/tmp").resolve(strict=True)
    require(not snapshot.is_relative_to(trusted) and not trusted.is_relative_to(snapshot),
            "trusted", "Keep reviewed code and producer exports in separate directories.")
    require(not any(scratch.is_relative_to(p) for p in (snapshot, trusted, SKILLS))
            and os.pathsep not in str(scratch), "TMPDIR",
            "Choose temporary storage outside the snapshot, trusted inputs and installation.")
    with TemporaryDirectory(prefix="nyestack-read-", dir=scratch) as tmp:
        replay = Replay(Path(tmp).resolve(), args.lean if policy["codec"] == JOURNAL else None)
        if policy["codec"] == JOURNAL:
            evidence = journal(args, files, policy, intent, replay, status, consumer)
        else:
            require(consumer is None, "codec", "Use an interpreted proof for project application.")
            evidence = frames(args, files, policy, intent, replay)
        files.recheck()
        require(provider(SKILLS) == status, "provider", "The installation changed. Reopen the decision.")
    binding = {k: policy[k] for k in ("codec", "provider", "engine", "run", "head", "acquisition",
                                      "intent", "consumer", "purpose", "epoch")}
    return dict(schema=SCHEMA, state="checked-at-cut", authority="none", policy=args.pin,
                environment=key(policy["environment"]), external=intent["external"], request=intent["request"],
                evidence=evidence, **binding)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    info = actions.add_parser("describe", help="Inspect a provider as data.", allow_abbrev=False)
    info.add_argument("--skills", type=Path, default=SKILLS, help="Physical skills directory to inspect.")
    check = actions.add_parser("read", help="Return a digest receipt for one approved cut.", allow_abbrev=False)
    check.add_argument("--pin", required=True, help="Independent SHA-256 of the current receiver policy.")
    check.add_argument("--intent", type=Path, required=True, help="Exact receiver request.")
    check.add_argument("--snapshot", type=Path, required=True, help="Immutable physical export directory.")
    for cmd in (info, check):
        cmd.add_argument("--lean", type=Path, help="Absolute path to the approved Lean executable.")
        cmd.add_argument("--policy", type=Path, required=cmd is check, help="Receiver-owned policy file.")
        cmd.add_argument("--trusted", type=Path, required=cmd is check, help="Reviewed verifier inputs.")
    args = parser.parse_args()
    os.umask(0o077)
    attempt = {}
    try:
        receipt = describe(args) if args.action == "describe" else read(args, attempt)
    except Refusal as error:
        print(json.dumps(dict(state="refused", field=error.field, repair=str(error), **attempt)), file=sys.stderr)
        return 2
    except (OSError, ValueError, RuntimeError) as error:
        print(json.dumps(dict(state="refused", field="input", **attempt,
                              repair=f"Check local files and encoding ({type(error).__name__}). Rerun the command.")),
              file=sys.stderr)
        return 2
    print(json.dumps(receipt, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
