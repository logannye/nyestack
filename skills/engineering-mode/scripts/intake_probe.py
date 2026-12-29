"""Extract elaborated telescopes from the pinned libraries separately from receiving proofs."""

import re

from engine_io import decode, encode, sha
import proof_shapes


DECL = re.compile(
    r"^\s*(?:@\[[^]]*\]\s*)?(?:(?:noncomputable|protected|public|nonrec|unsafe|partial|scoped)\s+)*"
    r"(?:abbrev|structure|class|inductive|def|theorem|lemma)\s+(?:_root_\.)?([^\s:\[\(\{⦃=,]+)"
)
MODULE = re.compile(r"(?:Mathlib|Std|Init)(?:\.[A-Za-z][A-Za-z0-9_]*)+")
LOOKUP = """
run_cmd do
  let rows : List (String × String × Nat) := @ROWS@
  let env ← getEnv
  liftTermElabM do
    for (m, s, line) in rows do
      let some idx := env.getModuleIdx? m.toName | throwError "missing module {m}"
      let mut candidates := #[]
      for n in env.header.moduleData[idx.toNat]!.constNames do
        if !n.isInternal && (n.toString == s || n.toString.endsWith ("." ++ s)) then
          if let some r ← findDeclarationRanges? n then
            if r.selectionRange.pos.line != line then continue
          candidates := candidates.push n
      let mut hits := #[]
      for n in candidates do
        let axioms ← collectAxioms n
        hits := hits.push (Json.arr #[← profile n, toJson (axioms.map toString)])
      IO.println (Json.arr #[toJson m, toJson s, toJson line, Json.arr hits]).compress

end ScienceProbe
"""


def check(condition, site, fix):
    if not condition:
        raise ValueError(f"{site}: NYE-INTAKE-03 source lookup held. {fix} Rerun intake_replay.py.")


def validate_catalog(catalog, expected):
    check(type(catalog) is dict and catalog.keys() == set(expected),
          "intake/catalog.json", "Reconcile every theory question in the original registry.")
    pins = {}
    for q, row in catalog.items():
        check(type(row) is list and len(row) == 4 and type(row[0]) is str and MODULE.fullmatch(row[0])
              and type(row[1]) is str and re.fullmatch(r"[\w']+(?:\.[\w']+)*", row[1]),
              q, "Supply one qualified module and a source declaration.")
        module, _, line, digest = row
        check(type(line) is int and line > 0 and type(digest) is str and re.fullmatch("[0-9a-f]{64}", digest)
              and pins.setdefault(module, digest) == digest, q, "Supply the one-based line and exact file digest.")


def source_files(lean, mathlib, catalog):
    validate_catalog(catalog, catalog)
    rows = {}
    for q, (module, spelling, line, digest) in catalog.items():
        root = mathlib if module.startswith("Mathlib.") else lean.parents[1] / "src/lean"
        path = root.joinpath(*module.split(".")).with_suffix(".lean")
        check(path.resolve(strict=True) == path, path, "Use the original physical source.")
        raw = path.read_bytes()
        lines = raw.decode().splitlines()
        match = line <= len(lines) and DECL.match(lines[line - 1])
        check(sha(raw) == digest and match and match[1] == spelling, f"{q} {path}:{line}",
              "Restore the reviewed source and confirm the declaration name on that line.")
        rows.setdefault((module, spelling, line), []).append(q)
    return rows


def observe(lean, mathlib, catalog, dest, invoke):
    rows = source_files(lean, mathlib, catalog)
    imports = sorted(set(row[0] for row in rows))
    literals = [f"({encode(m).decode()}, {encode(s).decode()}, {line})" for m, s, line in rows]
    text = "import Lean\n" + "".join(f"import {n}\n" for n in imports)
    text += proof_shapes.PROBE.split("run_cmd do")[0] + LOOKUP.replace("@ROWS@", "[" + ",".join(literals) + "]")
    path = dest / "SourceIndex.lean"
    path.write_text(text)
    raw = invoke(lean, "-j1", "-DwarningAsError=true", path.name)
    (dest / "sources.jsonl").write_bytes(raw)
    actual, missing = {}, []
    for record in raw.splitlines():
        mod, sym, line, hits = decode(record, path.name)
        k = (mod, sym, line)
        check(k in rows, k, "Emit each pinned declaration exactly once.")
        ids = rows.pop(k)
        if len(hits) != 1:
            missing.append([ids, mod, sym, line, len(hits)])
            continue
        sig, axioms = hits[0]
        proof_shapes.validate(sig, sig["name"], mod)
        for q in ids:
            actual[q] = dict(signature=sig, axioms=sorted(axioms))
    check(not rows and not missing, path.name, f"Resolve missing or ambiguous declarations {list(rows)} {missing}.")
    return actual
