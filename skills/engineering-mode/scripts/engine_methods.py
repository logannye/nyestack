"""Replay a saved method against an independently fixed store, context and exact conditional type."""

import argparse
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import ENVIRONMENT, Inputs, MIB, Refusal, Replay, decode, exact, key, natural, pin, regular, require, sha, tools
from engine_read import provider, SKILLS

SCHEMA = "nyestack.method-record/1"
STAGE = "nyestack.method-advance/1"
MODULES = ("PhaseZeroComplete", "Writer", "Method", "Use", "Record")
REVIEWED = "ef929922725c85f49c846fe19f2652e2a7cb020c6d2c11726542cca026b334e5"
VERSION = ENVIRONMENT["VERSION"]
LIMIT = 65536
# The separately qualified object reader needs a larger immutable provider.
# Neither the previous file proof codec nor the journal's import allowance changes.
LIBRARY_BYTES = 192 * MIB
ROOTS = ("exact", "sound", "delivered", "noWrongGoal", "appended", "transfer")
PORT = """import Record
namespace NyeStack.MethodPort
open Methods PhaseFour.Data Interchange

abbrev Answer := Tm × Tm
def response : Codec (Option Answer) := (term.product term).optional
def subject : Codec (Store × Ctx × Tm) := entry.list.product (term.list.product term)

def receive (raw request : Bytes) : Option (Record × Answer) :=
  match Record.codec.decode 1 Record.kind raw with
  | none => none
  | some r =>
    match r.replay with
    | none => none
    | some (T,t) =>
      if equal request (subject.encode 1 0 (r.store,r.context,T))
      then some (r,T,t) else none

theorem exact {raw request : Bytes} {r : Record} {T t : Tm} :
    receive raw request = some (r,T,t) ↔
    raw = Record.codec.encode 1 Record.kind r ∧
    r.replay = some (T,t) ∧ request = subject.encode 1 0 (r.store,r.context,T) := by
  constructor
  · intro h
    unfold receive at h
    split at h
    · cases h
    · next hread =>
      split at h
      · cases h
      · next hrun =>
        split at h
        · next goal =>
          cases h
          exact ⟨(Record.exact 1).mp hread,hrun,equal_iff.mp goal⟩
        · cases h
  · rintro ⟨bytes,run,goal⟩
    unfold receive
    rw [(Record.exact 1).mpr bytes]
    dsimp only
    rw [run]
    dsimp only
    rw [ite_eq_left (equal_iff.mpr goal)]

theorem sound {raw request : Bytes} {r : Record} {T t : Tm}
    (h : receive raw request = some (r,T,t)) :
    Has r.store r.context t T ∧
    subject.decode 1 0 request = some (r.store,r.context,T) :=
  ⟨Record.sound (exact.mp h).2.1,(Codec.exact subject).mpr (exact.mp h).2.2⟩

def send (raw request : Bytes) : Bytes :=
  response.encode 1 22 ((receive raw request).map Prod.snd)

theorem delivered {raw request : Bytes} {T t : Tm} :
    response.decode 1 22 (send raw request) = some (some (T,t)) ↔
    ∃ r : Record, receive raw request = some (r,T,t) := by
  unfold send
  rw [Codec.roundTrip]
  cases h : receive raw request with
  | none =>
    constructor
    · exact fun e => nomatch e
    · rintro ⟨_,e⟩
      cases e
  | some pair =>
    obtain ⟨r,answer⟩ := pair
    constructor
    · intro e
      change some (some answer) = some (some (T,t)) at e
      cases e
      exact ⟨r,rfl⟩
    · rintro ⟨q,e⟩
      cases e
      rfl

theorem noWrongGoal {raw request : Bytes} {r : Record} {T t : Tm}
    (wrong : request ≠ subject.encode 1 0 (r.store,r.context,T)) :
    receive raw request ≠ some (r,T,t) := fun h => wrong (exact.mp h).2.2


def extend (r : Record) (p : Methods.Plan) : Record := {r with stages := r.stages ++ [p]}

def saved (r : Record) : Bytes := Record.codec.encode 1 Record.kind r

def advance (raw request stage goal : Bytes) : Option (Record × Answer) :=
  match receive raw request with
  | none => none
  | some result =>
    match Record.plan.decode 1 0 stage with
    | none => none
    | some p => receive (saved (extend result.1 p)) goal

theorem appended {raw request stage goal : Bytes} {child : Record} {T t : Tm}
    (h : advance raw request stage goal = some (child,T,t)) :
    ∃ r : Record, ∃ U u p, receive raw request = some (r,U,u) ∧ stage = Record.plan.encode 1 0 p ∧
      child = extend r p ∧ receive (saved child) goal = some (child,T,t) := by
  unfold advance at h
  split at h
  · cases h
  · next pair prior =>
    obtain ⟨r,U,u⟩ := pair
    split at h
    · cases h
    · next p step =>
      have agrees := (Record.exact 1).mpr (exact.mp h).1
      have eq : extend r p = child := by
        unfold saved at agrees
        rw [Codec.roundTrip] at agrees
        exact Option.some.inj agrees
      cases eq
      exact ⟨r,U,u,p,prior,(Codec.exact Record.plan).mp step,rfl,h⟩

theorem transfer {raw request stage goal : Bytes} {child : Record} {T t : Tm}
    (h : advance raw request stage goal = some (child,T,t)) :
    Has child.store child.context t T ∧ subject.decode 1 0 goal = some (child.store,child.context,T) ∧
    ∃ r : Record, ∃ U u p, Has r.store r.context u U ∧ raw = saved r ∧ stage = Record.plan.encode 1 0 p ∧
      child = extend r p := by
  obtain ⟨r,U,u,p,prior,step,eq,now⟩ := appended h
  exact ⟨(sound now).1,(sound now).2,r,U,u,p,(sound prior).1,(exact.mp prior).1,step,eq⟩

end NyeStack.MethodPort
"""
CALL = r"""import MethodPort
open NyeStack.MethodPort
def readFrame (name : String) : IO (List UInt8) := do
  return (← IO.FS.readBinFile name).data.toList

def main : IO Unit := do
  let mut raw ← readFrame "candidate"
  let mut expected ← readFrame "request"
  if ← System.FilePath.pathExists "stage" then
    let stage ← readFrame "stage"
    let target ← readFrame "target"
    let some (child,_,_) := advance raw expected stage target | return
    raw := saved child
    expected := target
    IO.FS.writeBinFile "child" ⟨raw.toArray⟩
  let some (r,_,_) := receive raw expected | return
  IO.FS.writeBinFile "reply" ⟨(send raw expected).toArray⟩
  let remaining := (Methods.total r.telescope r.stages).premises
  IO.FS.writeFile "ports" (toString remaining.length ++ "\n" ++ toString r.stages.length ++ "\n")
"""


def describe(root):
    status = provider(root)
    return dict(schema=SCHEMA, extension=STAGE, provider=status["provider"], state=status["state"], engine=REVIEWED,
                lean=VERSION, module_names=MODULES, record=21, reply=22, request="local-subject/1",
                max_bytes=LIMIT, library_bytes=LIBRARY_BYTES, read_only=True, authority="none",
                order="newest-first", calibration="macOS arm64", availability="requires external approved modules")


def environment(files, directory, root):
    manifest = {}
    total = 0
    for name in MODULES:
        def trusted(suffix):
            path = name + suffix
            return files.read(directory / path, LIBRARY_BYTES - total, path)

        source = trusted(".lean")
        total += len(source)
        value = trusted(".olean")
        total += len(value)
        manifest[name] = {"source": sha(source), "object": sha(value)}
        (root / (name + ".olean")).write_bytes(value)
    require(key(manifest) == REVIEWED, "theory", "Rebuild the exact paired sources and objects on the reviewed pin.")


def validate(data, status, extending=False):
    extra = " stage target child" if extending else ""
    exact(data, "schema provider engine tools input request external purpose consumer run head epoch allow" + extra,
          "policy")
    require(data["schema"] == (STAGE if extending else SCHEMA), "schema", "Use the policy for this exact operation.")
    for name in extra.split():
        pin(data[name], name)
    require(status["state"] == "available" and data["provider"] == status["provider"], "provider",
            "Refresh the complete installation and approve this recipient.")
    require(data["engine"] == REVIEWED, "engine", "Enroll only a qualified method library.")
    for field in ("input", "request", "external", "consumer", "purpose", "run", "head"):
        pin(data[field], field)
    natural(data["epoch"], "epoch")
    require(data["allow"] is True, "permission", "Obtain permission to read this exact conditional result.")
    exact(data["tools"], "lean leanchecker", "tools")
    for name in ("lean", "leanchecker"):
        pin(data["tools"][name], name)


def replay(args):
    pin(args.pin, "pin")
    files, status = Inputs(), describe(SKILLS)
    policy = decode(files.read(args.policy, MIB, "policy", args.pin), "policy")
    extending = getattr(args, "action", None) == "advance"
    validate(policy, status, extending)
    require(args.trusted_local, "execution", "Use --trusted-local only with reviewed local theory and tools.")
    require(tools(args.lean, files) == policy["tools"], "tools", "Restore the approved toolchain.")
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        checked = Replay(root, args.lean)
        for dest, path, name in (("candidate", args.record, "input"), ("request", args.request, "request")):
            (root / dest).write_bytes(files.read(path, LIMIT, name, policy[name]))
        if extending:
            for field, path in (("stage", args.stage), ("target", args.target)):
                (root / field).write_bytes(files.read(path, LIMIT, field, policy[field]))
        environment(files, args.reviewed, root)
        require(checked.version() == VERSION, "lean.version", "Restore the qualified method toolchain.")
        core = checked.check("MethodPort", PORT.encode(), b"")
        observer = "import MethodPort\n" + "".join(f"#print axioms NyeStack.MethodPort.{n}\n" for n in ROOTS)
        report = "".join(f"'NyeStack.MethodPort.{n}' does not depend on any axioms\n" for n in ROOTS)
        checked.check("InspectMethod", observer.encode(), report.encode())
        handle = checked.check("Call", CALL.encode(), b"")
        out = checked.invoke("replay", args.lean, "-j1", "-DwarningAsError=true", "--run", "Call.lean")
        require(not out and (root / "reply").is_file(), "method",
                "Check canonical record, binder order, substitutions, store, context and requested result type.")
        answer = regular(root / "reply", LIMIT, "reply")
        counts = regular(root / "ports", 48, "ports")
        require(re.fullmatch(rb"[0-9]+\n[0-9]+\n", counts), "ports", "Rebuild the reviewed replay client.")
        residual, stages = map(int, counts.splitlines())
        if extending:
            child = regular(root / "child", LIMIT, "child")
            require(sha(child) == policy["child"], "child", "Reconstruct the exact new path including every earlier stage.")
        files.recheck()
        require(describe(SKILLS) == status, "provider", "Replay with unchanged receiver assets.")
        receipt = {k: policy[k] for k in ("provider", "engine", "consumer", "purpose", "run", "head", "epoch",
                                           "external", "input", "request")}
        receipt.update(schema=policy["schema"], policy=args.pin, result="checked-object-term", remaining=residual,
                       stages=stages, reply=sha(answer), checker=core, client=handle, authority="none",
                       availability="standalone only. Recheck current versions and grants before a live use.")
        if extending:
            receipt.update({k: policy[k] for k in ("stage", "target", "child")})
        return receipt, answer


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    action = parser.add_subparsers(dest="action", required=True)
    show = action.add_parser("describe", allow_abbrev=False)
    show.add_argument("--skills", type=Path, default=SKILLS)
    for name in ("read", "advance"):
        check = action.add_parser(name, allow_abbrev=False)
        extra = ("stage", "target") if name == "advance" else ()
        for flag in ("policy", "request", "record", "reviewed", "lean", *extra):
            check.add_argument("--" + flag, type=Path, required=True)
        check.add_argument("--pin", required=True)
        check.add_argument("--trusted-local", action="store_true")
    args = parser.parse_args()
    try:
        if args.action == "describe":
            result = describe(args.skills)
        else:
            result, _ = replay(args)
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get("state", "available") == "available" else 2
    except Refusal as exc:
        message = str(exc).replace("engine_read.py read", "engine_methods.py " + args.action)
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        message = "Inspect physical files, approved module digests and the method profile. Retry with reviewed inputs."
    print(f"NYE-METHOD-01 {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
