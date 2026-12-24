import Semantics

/-!
Code is a list of natural words. Word 4 is reserved. A program must
consume no external stack and produce exactly one value. This boundary
ends at the specified machine, before native or host code generation.
-/
namespace NyeStack.Extraction
set_option genInjectivity false
open NyeStack.Semantics

inductive Cmd where
  | read
  | push (n : Nat)
  | use (o : Op)

abbrev Code := List Cmd

def emit : Term → Code → Code
  | .input, k => .read :: k
  | .lit n, k => .push n :: k
  | .bin o l r, k => emit l (emit r (.use o :: k))

def run (x : Nat) : Code → List Nat → Option (List Nat)
  | [], s => some s
  | .read :: k, s => run x k (x :: s)
  | .push n :: k, s => run x k (n :: s)
  | .use o :: k, v :: u :: s => run x k (applyOp o u v :: s)
  | .use _ :: _, [_] => none
  | .use _ :: _, [] => none

theorem continuation (x : Nat) (t : Term) (k : Code) (s : List Nat) :
    run x (emit t k) s = run x k (eval x t :: s) := by
  induction t generalizing k s with
  | input => rfl
  | lit => rfl
  | bin o l r a b =>
    rw [emit,a,b]
    rfl

def word : Cmd → Nat
  | .read => 0
  | .use .add => 1
  | .use .mul => 2
  | .use .sub => 3
  | .push n => n + 5

def parse : Nat → Option Cmd
  | 0 => some .read
  | 1 => some (.use .add)
  | 2 => some (.use .mul)
  | 3 => some (.use .sub)
  | 4 => none
  | n+5 => some (.push n)

def encode : Code → List Nat
  | [] => []
  | i :: k => word i :: encode k

def decode : List Nat → Option Code
  | [] => some []
  | w :: ws => match parse w, decode ws with
    | some i, some k => some (i :: k)
    | none, _ => none
    | some _, none => none

theorem readWord (i : Cmd) : parse (word i) = some i := by
  cases i with
  | use o => cases o <;> rfl
  | _ => rfl

theorem canonical {w : Nat} {i : Cmd} (h : parse w = some i) : word i = w := by
  cases w with
  | zero => cases h; rfl
  | succ w =>
    cases w with
    | zero => cases h; rfl
    | succ w =>
      cases w with
      | zero => cases h; rfl
      | succ w =>
        cases w with
        | zero => cases h; rfl
        | succ w =>
          cases w with
          | zero => cases h
          | succ w => cases h; rfl

theorem roundTrip (k : Code) : decode (encode k) = some k := by
  induction k with
  | nil => rfl
  | cons i k ih => rw [encode,decode,readWord,ih]

theorem complete {ws : List Nat} {k : Code} (h : decode ws = some k) : encode k = ws := by
  induction ws generalizing k with
  | nil => cases h; rfl
  | cons w ws ih =>
    rw [decode] at h
    split at h
    · next i j a b =>
      cases h
      rw [encode,canonical a,ih b]
    · cases h
    · cases h

def execute (x : Nat) (ws : List Nat) : Option Nat :=
  match decode ws with
  | none => none
  | some k => match run x k [] with
    | some [y] => some y
    | none => none
    | some [] => none
    | some (_ :: _ :: _) => none

def compile (t : Term) := encode (emit t [])

theorem executeCompiled (x : Nat) (t : Term) : execute x (compile t) = some (eval x t) := by
  unfold execute compile
  rw [roundTrip]
  change (match run x (emit t []) [] with
    | some [y] => some y
    | none => none
    | some [] => none
    | some (_ :: _ :: _) => none) = _
  rw [continuation]
  rfl

theorem corresponds (t : Term) (x y : Nat) :
    execute x (compile t) = some y ↔ Derives x t y := by
  rw [executeCompiled]
  exact ⟨fun h => exactResult.mpr (Option.some.inj h),fun h => congrArg some (exactResult.mp h)⟩

theorem accepted {x y : Nat} {ws : List Nat} (h : execute x ws = some y) :
    ∃ k, encode k = ws ∧ run x k [] = some [y] := by
  unfold execute at h
  split at h
  · cases h
  · next k d =>
    split at h
    · next z e =>
      cases h
      exact ⟨k,complete d,e⟩
    · cases h
    · cases h
    · cases h

theorem order :
    execute 9 (compile (.bin .sub .input (.lit 2))) = some 7 ∧ execute 9 [7,0,3] = some 0 :=
  ⟨rfl,rfl⟩

theorem invalid (x : Nat) :
    decode [4] = none ∧ execute x [0,3] = none ∧ execute x [0,0] = none :=
  ⟨rfl,rfl,rfl⟩

end NyeStack.Extraction
