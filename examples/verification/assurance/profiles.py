"""Check the same 204 interfaces under two compilers. Keep version-specific obligations separate."""

from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
OBSERVER = HERE.parents[2] / "skills/verify-contracts/references/lean/Observer.lean"
OBSERVER_SHA = "e9e91f1feafa5cc22e44b16806806fbe8ca82b11ec6c2358e44cf3b8004dc1df"
AXIOMS = re.compile(r"^'([^']+)' (?:does not depend on any axioms|depends on axioms: \[([\w., ]+)\])$", re.M)


def need(ok, at, fix):
    if not ok:
        raise ValueError(f"{at}: NYE-A2-08 cross-version use held. {fix} Repeat the two compiler checks.")


def digest(data):
    return sha256(data).hexdigest()


def display(names):
    yield "set_option format.width 400"
    for name in names:
        yield f"set_option pp.universes true in\n#check @{name}\n#print axioms {name}"


def parse(log, names):
    start, rows = 0, {}
    for match in AXIOMS.finditer(log):
        name, used = match.groups()
        text = " ".join(log[start:match.start()].split())
        need(name not in rows and text.lstrip("@").startswith(name), name,
             "Keep one type and one axiom observation per export.")
        rows[name] = dict(display=text, axioms=sorted(used.split(", ") if used else []))
        start = match.end()
    need(list(rows) == list(names) and not log[start:].strip(), "Combined.lean",
         "Observe all named exports in order and examine any additional messages.")
    return rows


def profile(log, records, names):
    rows = parse(log, names)
    seen = []
    for line in records.splitlines():
        row = json.loads(line)
        name = row["name"]
        need(name in rows and name not in seen, name, "Inspect missing or duplicate compiled declarations.")
        seen.append(name)
        # Match formal.py's canonical type and definition fingerprint. Proof terms may vary.
        shape = json.dumps([row["signature"], row["body"]], ensure_ascii=True, separators=(",", ":"))
        rows[name].update(kind=row["kind"], shape=digest(shape.encode("ascii")),
                          type_sha256=digest(row["signature"].encode()))
    need(seen == list(names), "compiled modules", "Reconcile the complete ordered export set.")
    return rows


def compare(pins, rows, secondary):
    need(rows.keys() == pins.keys(), "profile", "Restore all declarations before comparison.")
    for n, row in rows.items():
        pin = pins[n]
        for key in ("kind", "type_sha256", "shape", "axioms", "display"):
            if secondary and key == "display":
                continue  # The renderer changed. Compare the elaborated type instead.
            required = pin["engine"].get(key, pin[key]) if secondary else pin[key]
            need(row[key] == required, n, f"Recheck {key} on this exact toolchain and review its pin.")
    return dict(declarations=len(pins), axiom_free=sum(not row["axioms"] for row in rows.values()),
                other_axioms=sum(row["axioms"] != pins[k]["axioms"] for k, row in rows.items()),
                other_shapes=sum(row["shape"] != pins[k]["shape"] for k, row in rows.items()))


def inspect(tools, root, log, pins, secondary):
    """Reuse the protected canonicalizer. The legacy internal axiom API differs on the newer Lean."""
    raw = OBSERVER.read_bytes()
    need(digest(raw) == OBSERVER_SHA, OBSERVER, "Review the observer before adapting it.")
    # Inspect constants in a new process. Nothing from the release ZIP is run as an observer.
    program = raw.decode().split("def profile", 1)[0] + """
def observeExport (env : Environment) (n : Name) : IO Unit := do
  let some c := env.find? n | throw <| IO.userError s!"unresolved declaration {n}"
  let kind := match c with
    | .thmInfo _ => "theorem"
    | .defnInfo _ => "definition"
    | .inductInfo _ => "inductive"
    | _ => "unexpected"
  let shape := if kind == "theorem" then "" else
    match c.value? true with
    | some e => reprStr (canonical e)
    | none => ""
  IO.println (Json.mkObj [
    ("name", toJson n.toString), ("kind", toJson kind),
    ("signature", toJson (reprStr (c.levelParams, canonical c.type))), ("body", toJson shape)
  ]).compress

unsafe def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  withImportModules #[{module := "Combined".toName}] {} fun env => do
    for label in args do observeExport env label.toName
"""
    (root / "Interfaces.lean").write_text(program)
    records = tools.invoke(root, "--run", "Interfaces.lean", *pins)
    return compare(pins, profile(log, records, pins), secondary)
