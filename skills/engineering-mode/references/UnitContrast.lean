import LinearMass

/-! A panel owner supplies tasks, scoring and weights independently.
Inputs are in one score unit. A comparison stores both exact numerators
and their common weight. A task with zero weight is still in the roster. -/
namespace NyeStack.UnitContrast
open LinearMass
set_option genInjectivity false

structure Spec where
  weight : Nat → Nat
  before : Nat → Nat
  after : Nat → Nat

structure Row where
  id : Nat
  prev : Nat
  next : Nat

def census (s : Spec) (n : Nat) : List Row → Bool
  | [] => decide (n=0)
  | r::rs =>
    match n with
    | 0 => false
    | k+1 => if decide (r.id = k ∧ r.prev = s.before k ∧ r.next = s.after k)
             then census s k rs else false

def value (s : Spec) (f : Row → Nat) (rows : List Row) : Nat :=
  rows.foldr (fun row total => total + s.weight row.id * f row) 0

theorem consValue (s : Spec) (f : Row → Nat) (row : Row) (rs : List Row) :
    value s f (row::rs) = value s f rs + s.weight row.id * f row := rfl

theorem recover (s : Spec) (n : Nat) (rows : List Row) (ok : census s n rows = true)
    (f : Row → Nat) (g : Nat → Nat)
    (agrees : ∀ row, row.prev = s.before row.id → row.next = s.after row.id → f row = g row.id) :
    value s f rows = dot counts n s.weight g := by
  induction rows generalizing n with
  | nil =>
    cases n with
    | zero => rfl
    | succ _ => cases ok
  | cons row rs ih =>
    cases n with
    | zero => cases ok
    | succ k =>
      have e : census s (k+1) (row::rs) =
          (if decide (row.id = k ∧ row.prev = s.before k ∧ row.next = s.after k)
           then census s k rs else false) := rfl
      rw [e] at ok
      split at ok
      · rename_i good
        obtain ⟨id,a,b⟩ := of_decide_eq_true good
        have use := agrees row (by rw [id]; exact a) (by rw [id]; exact b)
        rw [consValue,ih k ok,use,id]
        rfl
      · cases ok

def report (s : Spec) (n : Nat) (rows : List Row) : Option (Nat × Nat × Nat) :=
  if census s n rows && decide (0 < value s (fun _ => 1) rows) then
    some (value s Row.prev rows,value s Row.next rows,value s (fun _ => 1) rows)
  else none

def expected (s : Spec) (n : Nat) :=
  (dot counts n s.weight s.before,dot counts n s.weight s.after,dot counts n s.weight (fun _ => 1))

theorem weighted (s : Spec) (n : Nat) (rows : List Row) (x : Nat × Nat × Nat)
    (ok : report s n rows = some x) :
    x = expected s n ∧ 0 < x.2.2 := by
  unfold report at ok
  cases e : census s n rows with
  | false => rw [e] at ok; cases ok
  | true =>
    rw [e] at ok
    cases w : decide (0 < value s (fun _ => 1) rows) with
    | false => rw [w] at ok; cases ok
    | true =>
      rw [w] at ok
      have eq := Option.some.inj ok
      rw [← eq]
      refine ⟨?_,of_decide_eq_true w⟩
      rw [recover s n rows e Row.prev s.before (fun _ a _ => a),
          recover s n rows e Row.next s.after (fun _ _ b => b),
          recover s n rows e (fun _ => 1) (fun _ => 1) (fun _ _ _ => rfl)]
      rfl

def taskA : Row := ⟨0,56,64⟩
def taskB : Row := ⟨1,64,48⟩
def base : Spec :=
  ⟨fun _ => 1,(fun | 0 => 56 | _+1 => 64),(fun | 0 => 64 | _+1 => 48)⟩
def pooled : Spec := { base with weight := fun | 0 => 4 | _+1 => 1 }

theorem tasks : expected base 2 = (120,112,2) ∧ expected pooled 2 = (288,304,5) :=
  ⟨((weighted base 2 [taskB,taskA] (120,112,2) rfl).1).symm,
   ((weighted pooled 2 [taskB,taskA] (288,304,5) rfl).1).symm⟩

theorem repeated :
    report base 2 [taskB,taskA,taskA] = none ∧ report base 2 [taskB,taskB] = none :=
  ⟨rfl,rfl⟩

theorem noneEligible :
    report {base with weight := fun _ => 0} 2 [taskB,taskA] = none := rfl

end NyeStack.UnitContrast
