"""Interactive Lean elaboration for *reviewed*, bounded search. Never imported by the cold proof."""

PROBE = r"""
set_option Elab.async false
open Lean Meta Elab Tactic
namespace NyeProbe

structure Attempt where
  parent : Nat
  code : String
  rules : List String
  limit : Nat
  deriving FromJson

def send (j : Json) : IO Unit := do
  let out ← IO.FS.Handle.mk "/dev/stdout" .write
  out.putStrLn ("NYE " ++ j.compress)
  out.flush

def state : TacticM Json := do
  let mut goals := #[]
  for g in ← getUnsolvedGoals do
    let record ← g.withContext do
      let tgt ← instantiateMVars (← g.getType)
      if tgt.hasSorry then throwError "unresolved term in target"
      let mut locals := #[]
      for d in ← getLCtx do
        if d.isImplementationDetail then continue
        let ty ← instantiateMVars d.type
        if ty.hasSorry then throwError "unresolved local type"
        let value ← d.value?.mapM fun v => do pure (← ppExpr (← instantiateMVars v)).pretty
        locals := locals.push <| Json.mkObj [
          ("value", toJson value),
          ("binder", toJson d.userName.toString), ("type", toJson (← ppExpr ty).pretty),
          ("prop", toJson (← isProp ty)), ("mode", toJson (reprStr d.binderInfo))]
      pure <| Json.mkObj [
        ("target", toJson (← ppExpr tgt).pretty), ("shape", toJson (reprStr tgt)), ("context", Json.arr locals),
        ("head", toJson (tgt.consumeMData.getAppFn.constName?.map toString))]
    goals := goals.push record
  return Json.arr goals

-- Select hypotheses by definitional equality within one metavariable context.
-- Every branch restores that context. No rule can consume a mismatched witness.
partial def joins (name : String) (vs : Array Expr) (modes : Array BinderInfo)
    (remaining : List Expr) (result : Expr) (facts : Array LocalDecl)
    (limit : Nat) : MetaM (Array Json) := do
  if limit == 0 then return #[]
  match remaining with
  | [] =>
    let goal ← instantiateMVars result
    if goal.hasExprMVar || !(← isProp goal) then return #[]
    for d in facts do
      if ← isDefEq d.type goal then return #[]
    let mut terms := #[]
    let mut bindings := #[]
    for v in vs, mode in modes do
      let value ← instantiateMVars v
      if value.hasExprMVar && mode.isExplicit then return #[]
      let text := (← ppExpr value).pretty 4096
      bindings := bindings.push <| toJson text
      if mode.isExplicit then terms := terms.push ("(" ++ text ++ ")")
    return #[Json.mkObj [("rule",toJson name),("arguments",Json.arr bindings),
      ("conclusion",toJson (← ppExpr goal).pretty),
      ("application",toJson (String.intercalate " " (name :: terms.toList)))]]
  | v :: rest =>
    let mut rows := #[]
    for d in facts do
      let snapshot ← getMCtx
      if ← isDefEq (← inferType v) d.type then
        if ← isDefEq v d.toExpr then
          rows := rows ++ (← joins name vs modes rest result facts (limit - rows.size))
      setMCtx snapshot
      if rows.size ≥ limit then break
    return rows

def offers (names : List String) : TacticM Json := withMainContext do
  let mut facts := #[]
  for d in ← getLCtx do
    if !d.isImplementationDetail && (← isProp d.type) then facts := facts.push d
  let mut rows := #[]
  for name in names do
    let snapshot ← getMCtx
    let e ← mkConstWithFreshMVarLevels name.toName
    let (vs, modes, result) ← forallMetaTelescope (← inferType e)
    let mut needed := #[]
    for v in vs, mode in modes do
      if mode.isExplicit && (← isProp (← inferType v)) then needed := needed.push v
    if 0 < needed.size && needed.size ≤ 6 then
      rows := rows ++ (← withReducibleAndInstances <|
        joins name vs modes needed.toList result facts 6)
    else if modes.all (fun m => !m.isExplicit) && result.isAppOfArity ``Iff 2 then
      let left := result.getAppArgs[0]!
      let right := result.getAppArgs[1]!
      for (side, premise, conclusion) in [(".mp",left,right), (".mpr",right,left)] do
        let arg ← mkFreshExprMVar premise
        rows := rows ++ (← withReducibleAndInstances <|
          joins (name ++ side) (vs.push arg) (modes.push .default) [arg] conclusion facts 3)
    setMCtx snapshot
  return Json.arr rows

def perform (a : Attempt) : TacticM (Option Json) := do
  if a.code.isEmpty then return some (← offers a.rules)
  let .ok tac := Parser.runParserCategory (← getEnv) `tactic a.code | throwError "invalid syntax"
  withoutRecover (evalTactic tac)
  return none

elab "nyProbe" : tactic => do
  let some decl ← Term.getDeclName? | throwError "missing owning declaration"
  unless decl == `nyAnswer do throwError "expected the nyAnswer declaration"
  if (← getThe Core.State).messages.hasErrors then throwError "malformed target or imports"
  let input ← IO.FS.Handle.mk "/dev/stdin" .read
  let mut saved := #[← Tactic.saveState]
  send <| Json.mkObj [("goals", ← state)]
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let .ok (a : Attempt) := (Json.parse line >>= fromJson?) | throwError "attempt"
    let some prev := saved[a.parent]? | throwError "parent"
    prev.restore true
    let hb ← IO.getNumHeartbeats
    try
      let out ← controlAt CoreM fun runInBase =>
        withReader (fun c => { c with initHeartbeats := hb, maxHeartbeats := a.limit }) <|
          runInBase (perform a)
      if let some rows := out then
        send <| Json.mkObj [("offers", rows), ("cost", toJson ((← IO.getNumHeartbeats) - hb))]
        continue
      let goals ← state
      let cost := (← IO.getNumHeartbeats) - hb
      send <| Json.mkObj [("id", toJson saved.size), ("goals", goals), ("cost", toJson cost)]
      if (← getUnsolvedGoals).isEmpty then break
      saved := saved.push (← Tactic.saveState)
    catch ex =>
      send <| Json.mkObj [("error", toJson (← ex.toMessageData.toString)),
        ("cost", toJson ((← IO.getNumHeartbeats) - hb))]
end NyeProbe
"""
