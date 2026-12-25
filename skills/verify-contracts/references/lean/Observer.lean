import Lean

open Lean

-- Only bound variable names and elaborator metadata are erased. Preserve binder
-- modes, de Bruijn indices, constants, universe levels, literals and projections.
partial def canonical : Expr → Expr
  | .lam _ t b i => .lam .anonymous (canonical t) (canonical b) i
  | .forallE _ t b i => .forallE .anonymous (canonical t) (canonical b) i
  | .letE _ t v b i => .letE .anonymous (canonical t) (canonical v) (canonical b) i
  | .mdata _ e => canonical e
  | .app f a => .app (canonical f) (canonical a)
  | .proj n i e => .proj n i (canonical e)
  | e => e

def profile (env : Environment) (modName : Name) : IO Unit := do
  let some idx := env.getModuleIdx? modName | throw <| IO.userError "missing requested module"
  let data := env.header.moduleData[idx.toNat]!
  IO.println (toJson (data.imports.map (fun imp => imp.module.toString))).compress
  for n in data.constNames do
    let some c := env.find? n | throw <| IO.userError s!"unresolved declaration {n}"
    let kind := match c with
      | .thmInfo _ => "theorem"
      | .axiomInfo _ => "axiom"
      | .defnInfo _ => "definition"
      | .opaqueInfo _ => "opaque"
      | .ctorInfo _ => "constructor"
      | .inductInfo _ => "inductive"
      | .recInfo _ => "recursor"
      | .quotInfo _ => "quotient"
    let (assumptions, _) ← (collectAxioms n : CoreM (Array Name)).toIO {fileName := "Observe", fileMap := default} {env}
    let edges := c.getUsedConstantsAsSet.toList.map toString
    let shape := if kind == "theorem" then "" else
      match c.value? true with
      | some e => reprStr (canonical e)
      | none => ""
    IO.println (Json.mkObj [
      ("name", toJson n.toString), ("kind", toJson kind), ("internal", toJson n.isInternal),
      ("axioms", toJson (assumptions.map toString)), ("requires", toJson edges),
      ("signature", toJson (reprStr (c.levelParams, canonical c.type))), ("body", toJson shape)
    ]).compress

-- Read the compiled module in a fresh process without loading its elaborator extensions.
unsafe def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let [target] := args | throw <| IO.userError "supply one module name"
  let name := target.toName
  withImportModules #[{module := name}] {} fun env => profile env name
