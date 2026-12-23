import Applications

/-! A small algebra for exercising the public API without an external calculus.
    The judgments mean t = A above a context-dependent lower bound. This is
    deliberately only a model of Kernel. -/
namespace NyeStack.Controls
open Kernel

abbrev arithmetic : Kernel where
  Ctx := Nat
  Tm := Nat
  has g t A := g ≤ t ∧ t = A
  check g t A := decide (g ≤ t ∧ t = A)
  decides _ _ _ := decide_eq_true_iff
  pi _ B := B
  app f x := f + x
  sub x B := B + x
  applyLaw _ _ _ _ _ f x :=
    ⟨Nat.le_trans f.1 (Nat.le_add_right _ _),by rw [f.2,x.2]⟩

def exportAt (n : Nat) : arithmetic.Declaration 0 := ⟨n,n,Nat.zero_le _,rfl⟩
def fn : Key := ⟨10,1,0⟩
def arg : Key := ⟨20,1,0⟩
def aliasArg : Key := ⟨20,1,1⟩

def catalog : arithmetic.Catalog 0 := fun k =>
  if k = fn then some (exportAt 5)
  else if k = arg ∨ k = aliasArg then some (exportAt 2)
  else none

def usingKey (k : Key) : Recipe arithmetic := .call 2 5 (.use fn) (.use k)

def current : arithmetic.Request 0 := ⟨7,catalog,fun k => decide (k ≠ arg)⟩

theorem nextUse :
    ((usingKey arg).replay catalog 7 = some 7) ∧
    (current.run (usingKey arg)).isSome = false ∧
    (current.run (usingKey aliasArg)).isSome = true := by decide

theorem stale : (usingKey ⟨20,0,0⟩).replay catalog 7 = none := by decide
theorem changedGoal : (usingKey arg).replay catalog 8 = none := by decide
theorem changedBinder : (Recipe.call (K := arithmetic) 3 5 (.use fn) (.use arg)).replay catalog 7 = none := by decide
theorem changedContext : (arithmetic.submit 3 2 2).isSome = false := by decide
theorem wrongClaim :
    ((checker catalog).submit ⟨(7 : Nat),trivial⟩ (6 : Nat) (usingKey arg)).isSome = false := by decide
theorem duplicate : (extend catalog fn (exportAt 9)).isSome = false := by decide

def composed : Recipe arithmetic := .call 7 5 (.use fn) (usingKey aliasArg)
theorem nested : composed.replay current.view 12 = some 12 := by decide

def addTwo := specialize (K := arithmetic) (g := 0) (A := 2) 5 ⟨2,Nat.zero_le _,rfl⟩
def closed := addTwo.plug (fun _ => fact (exportAt 5)) (fun _ => rfl)

theorem explicitPorts :
    (closed.assemble (fun i => Empty.elim i.2)).val = 7 := rfl

end NyeStack.Controls
