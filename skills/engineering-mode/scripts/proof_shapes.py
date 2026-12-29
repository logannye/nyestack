"""Read ordered binders from elaborated Lean declarations. Compact terms are for retrieval only."""

from engine_io import decode, encode, key
from proof_catalog import fields, references, require


# A number points to a previous telescope slot. A $ index is bound inside
# that slot. Preserve repetitions. The committed type digest, not this
# search projection, fixes the full universes and elaborated signature.
TEMPLATE = """
open Lean Meta Elab Command
namespace ScienceProbe

def mode (b : BinderInfo) : String :=
  match b with
  | .default => "explicit"
  | .implicit => "implicit"
  | .strictImplicit => "strict"
  | .instImplicit => "instance"

partial def term (vs : Array Expr) (e : Expr) : Json := Id.run do
  match e with
  | .fvar _ => return toJson (vs.idxOf e)
  | .bvar i => return toJson ("$" ++ toString i)
  | .mvar _ => return .null
  | .const n _ => return toJson n.toString
  | .app .. => return .arr (#[term vs e.getAppFn] ++ e.getAppArgs.map (term vs))
  | .forallE _ a b i => return .arr #[toJson ("∀" ++ mode i), term vs a, term vs b]
  | .lam _ a b i => return .arr #[toJson ("λ" ++ mode i), term vs a, term vs b]
  | .letE _ t a b _ => return .arr #[toJson "let", term vs t, term vs a, term vs b]
  | .sort u => return toJson ("Sort " ++ toString u)
  | .lit l => return toJson (reprStr l)
  | .proj n i v => return .arr #[toJson ("." ++ n.toString ++ "." ++ toString i), term vs v]
  | .mdata _ x => return term vs x

def profile (n : Name) : MetaM Json := do
  let c ← getConstInfo n
  let typ := c.type
  forallTelescope typ fun vs e => do
    let mut slots := #[]
    for v in vs do
      let d ← v.fvarId!.getDecl
      slots := slots.push (Json.mkObj [
        ("name", toJson d.userName.eraseMacroScopes.toString), ("mode", toJson (mode d.binderInfo)),
        ("type", toJson ((← ppExpr d.type).pretty 200)), ("term", term vs d.type)])
    return Json.mkObj [("name",toJson n.toString), ("arguments", .arr slots),
      ("universes", toJson (c.levelParams.map toString)),
      ("conclusion", toJson ((← ppExpr e).pretty 200)), ("term",term vs e)]

run_cmd do
  let names : List String := @NAMES@
  liftTermElabM do
    for n in names do
      IO.println @REPORT@.compress

end ScienceProbe
"""


PROBE = TEMPLATE.replace("@REPORT@", "(← profile n.toName)")
ROOT_PROBE = TEMPLATE.replace(
    "@REPORT@", "(Json.arr #[← profile n.toName, toJson ((← getConstInfo n.toName).getUsedConstantsAsSet.toList.map toString)])",
)


def check_term(term, size, where, depth=0):
    if type(term) is list:
        require(1 <= len(term) <= 2048, where, "Supply a nonempty application or binder.")
        head = term[0]
        binder = type(head) is str and (head == "let" or head.startswith(("∀", "λ")))
        if binder:
            require((len(term) == 4 if head == "let" else
                     len(term) == 3 and head[1:] in ("explicit", "implicit", "strict", "instance")),
                    where, "Restore the nested binder shape and mode from replay --signatures.")
        for i, part in enumerate(term):
            # A binder's domain and a let value are outside its own scope.
            check_term(part, size, where, depth + int(binder and i == len(term) - 1))
    elif type(term) is str and term.startswith("$"):
        index = term[1:]
        require(len(index) <= len(str(depth)) and index.isascii() and index.isdigit()
                and int(index) < depth and str(int(index)) == index, where,
                "Use a bound variable in scope. Regenerate with replay --signatures.")
    else:
        require((type(term) is int and 0 <= term < size) or
                (type(term) is str and 0 < len(term) <= 4096), where,
                "Use a symbol or an earlier argument position. Regenerate with replay --signatures.")


def validate(row, law, where):
    fields(row, "name arguments universes conclusion term", where)
    args = row["arguments"]
    require(row["name"] == law and type(args) is list and len(args) <= 512 and
            type(row["universes"]) is list and all(type(u) is str for u in row["universes"])
            and type(row["conclusion"]) is str and row["conclusion"], where,
            "Restore the Lean telescope of this exact law.")
    for i, slot in enumerate(args):
        at = f"{where}.arguments[{i}]"
        fields(slot, "name type mode term", at)
        require(slot["mode"] in ("explicit", "implicit", "strict", "instance") and
                all(type(slot[k]) is str and slot[k] for k in ("name", "type")), at,
                "Restore the parameter name, type and binder mode from Lean.")
        check_term(slot["term"], i, at)
    check_term(row["term"], len(args), where)


def signature(lib, entry, row):
    law = entry["law"]
    validate(row, law["theorem"], law["path"])
    target = lib.modules[law["path"]]["exports"][law["theorem"]]
    return dict(row, shape=target["shape"], entry=key(entry))


def targets(entries):
    """Bind each public declaration to its registered source, including repeated uses."""
    result = {}
    for entry in entries.values():
        for ref in references(entry):
            name = ref["theorem"]
            require(result.setdefault(name, ref["path"]) == ref["path"], name,
                    "Resolve the two modules claiming this name before assigning a provider.")
    return result


def body(row):
    return {k: v for k, v in row.items() if k not in ("entry", "shape")}


def observe(lib, kernel, entries, modules):
    """Read the ordered type of every reviewed root under the joint import."""
    names = list(targets(entries))
    prefix = "import Lean\n" + "".join(f"import {name}\n" for name in modules)
    rows, edges = {}, {}
    registered = targets(lib.entries).keys()
    # Keep each observation under the bounded verifier output contract.
    for start in range(0, len(names), 48):
        part = names[start:start + 48]
        source = kernel.root / f"ScienceProbe{start}.lean"
        require(not source.exists(), source, "Rename the module colliding with the signature reader.")
        source.write_text(prefix + ROOT_PROBE.replace("@NAMES@", encode(part).decode()), encoding="utf-8")
        data = kernel.invoke("signatures", kernel.lean, "-j1", "-DwarningAsError=true", source.name)
        batch = [decode(line, "signatures") for line in data.splitlines()]
        require(len(batch) == len(part), "signatures", "Restore one ordered signature per declaration.")
        for name, (row, refs) in zip(part, batch):
            validate(row, name, name)
            rows[name] = row
            edges[name] = sorted((registered & set(refs)) - {name})
    laws = {label: signature(lib, entry, rows[entry["law"]["theorem"]]) for label, entry in entries.items()}
    return laws, rows, edges


def projection(lib, observations):
    """Reconstruct the search table solely from fresh replays of the core tables."""
    roots, edges = {}, {}
    for record in observations:
        for name, row in record["declarations"].items():
            deps = record["dependencies"][name]
            require(roots.setdefault(name, row) == row and edges.setdefault(name, deps) == deps, name,
                    "Reconcile repeated declarations and references across the two joint imports.")
    paths = targets(lib.entries)
    require(roots.keys() == paths.keys(), "declarations", "Replay every table in this provider.")
    for name, refs in edges.items():
        require(refs == sorted(set(refs)) and name not in refs and set(refs) <= roots.keys(), name,
                "Restore sorted direct references to other catalog declarations and rerun rebuild-signatures.")
    laws = {label: signature(lib, entry, roots[entry["law"]["theorem"]])
            for label, entry in lib.entries.items()}
    extra = {}
    for name in roots.keys() - {row["name"] for row in laws.values()}:
        exported = lib.modules[paths[name]]["exports"][name]
        extra[name] = dict(roots[name], shape=exported["shape"])
    return dict(version=2, laws=laws, declarations=extra, dependencies=edges)


def render(index):
    """Keep each generated row on one line so a changed entry is easy to review."""
    def table(name):
        rows = [b"    " + encode(label) + b": " + encode(row) for label, row in sorted(index[name].items())]
        return b"  " + encode(name) + b": {\n" + b",\n".join(rows) + b"\n  }"

    chunks = [table(n) for n in ("declarations", "dependencies", "laws")]
    chunks.append(b'  "version": ' + encode(index["version"]))
    return b"{\n" + b",\n".join(chunks) + b"\n}\n"


def load_projection(lib):
    """One checked projection per declaration, shared across every role and entry."""
    index = lib.table("proof-shapes.json")
    fields(index, "version laws declarations dependencies", "proof-shapes.json")
    require(type(index["version"]) is int and index["version"] == 2 and type(index["laws"]) is dict
            and index["laws"].keys() == lib.entries.keys() and type(index["declarations"]) is dict,
            "proof-shapes.json", "Regenerate ordered signatures with proof_library.py replay --signatures.")
    declarations = {}
    for name, row in index["laws"].items():
        fields(row, "name arguments universes conclusion term entry shape", name)
        payload = body(row)
        if signature(lib, lib.entries[name], payload) != row:
            raise ValueError(f"proof-shapes.json.laws.{name}: NYE-LIB-01 stale entry or declaration. "
                             f"Discovery held. Run proof_library.py replay {name} --signatures with the "
                             "reviewed pins. Replace this record from replay, regenerate the registry "
                             "and rerun proof_library.py explore --overview.")
        require(declarations.setdefault(row["name"], payload) == payload, name,
                "Reconcile signatures of the shared law from one joint import.")
    paths = targets(lib.entries)
    required = paths.keys() - declarations.keys()
    diff = required.symmetric_difference(index["declarations"])
    if diff:
        raise ValueError(f"proof-shapes.json.declarations.{min(diff)}: NYE-LIB-01 inconsistent inventory. "
                         "Discovery held. Regenerate non-law signatures with proof_library.py replay --signatures "
                         "and rerun proof_library.py explore --overview.")
    for name, row in index["declarations"].items():
        at = "proof-shapes.json.declarations." + name
        fields(row, "name arguments universes conclusion term shape", at)
        payload = body(row)
        validate(payload, name, at)
        require(row["shape"] == lib.modules[paths[name]]["exports"][name]["shape"], at,
                "Refresh this signature from its module using proof_library.py replay --signatures.")
        declarations[name] = payload
    edges = index["dependencies"]
    require(type(edges) is dict and edges.keys() == declarations.keys(), "proof-shapes.json.dependencies",
            "Regenerate references for every core declaration from replay --signatures.")
    for name, refs in edges.items():
        require(type(refs) is list and all(type(n) is str and n != name and n in declarations for n in refs)
                and refs == sorted(set(refs)), "proof-shapes.json.dependencies." + name,
                "Restore sorted, distinct direct references from replay --signatures.")
    return index["laws"], declarations, edges


def load_catalog(lib):
    laws, declarations, _ = load_projection(lib)
    return laws, declarations


def load_signatures(lib):
    return load_catalog(lib)[0]



def head(term):
    """The elaborated outer symbol. Numeric values denote bound arguments."""
    while type(term) is list:
        term = term[0]
    return term if type(term) is str else "@" + str(term)


def symbols(term):
    if type(term) is list:
        for part in term:
            yield from symbols(part)
    else:
        yield head(term)


def matches(row, *, conclusion=None, binders=(), contains=()):
    """Search syntax only. Preserve slot order, repeated symbols and variable identity."""
    if conclusion is not None and head(row["term"]) != conclusion:
        return False
    args = row["arguments"]
    if any(i >= len(args) or head(args[i]["term"]) != h for i, h in binders):
        return False
    if contains:
        from collections import Counter
        pool = Counter(symbols(row["term"]))
        for arg in args:
            pool.update(symbols(arg["term"]))
        if Counter(contains) - pool:
            return False
    return True
