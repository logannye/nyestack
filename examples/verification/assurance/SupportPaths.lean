import Capability

/-! Paths run from a consumer to a provider. An edge can stand for a premise,
    a configuration read or an information flow. The receiver supplies the graph. -/
namespace NyeStack.Support
universe u

structure Graph (V : Type u) where
  parents : V → List V
  flagged : V → Bool

variable {V : Type u} (g : Graph V)

/-- Length counts edges. A flagged input has distance zero. -/
inductive Path : V → Nat → Prop where
  | root {x} : g.flagged x = true → Path x 0
  | step {x y n} : y ∈ g.parents x → Path y n → Path x (n+1)

def within : Nat → V → Bool
  | 0, x => g.flagged x
  | n+1, x => g.flagged x || (g.parents x).any (within n)

theorem within_iff (budget : Nat) (x : V) :
    within g budget x = true ↔ ∃ n, n ≤ budget ∧ Path g x n := by
  induction budget generalizing x with
  | zero =>
    rw [within]
    constructor
    · exact fun h => ⟨0,Nat.le_refl _,.root h⟩
    · rintro ⟨n,le,h⟩
      have e : n = 0 := Nat.eq_zero_of_le_zero le
      subst n
      cases h with | root a => exact a
  | succ n ih =>
    rw [within,Bool.or_eq_true,List.any_eq_true]
    constructor
    · rintro (f | ⟨y,m,p⟩)
      · exact ⟨0,Nat.zero_le _,.root f⟩
      · obtain ⟨d,b,h⟩ := (ih y).mp p
        exact ⟨d+1,Nat.succ_le_succ b,.step m h⟩
    · rintro ⟨d,b,p⟩
      cases p with
      | root f => exact .inl f
      | @step _ y k m h => exact .inr ⟨y,m,(ih y).mpr ⟨k,Nat.le_of_succ_le_succ b,h⟩⟩

/-- Check a submitted trace, excluding the initial consumer from the list. -/
def trace [DecidableEq V] (x : V) : List V → Bool
  | [] => g.flagged x
  | y :: ys => decide (y ∈ g.parents x) && trace y ys

theorem trace_path [DecidableEq V] {x : V} {xs : List V} (h : trace g x xs = true) :
    Path g x xs.length := by
  induction xs generalizing x with
  | nil => exact .root h
  | cons y ys ih =>
    rw [trace,Bool.and_eq_true] at h
    exact .step (of_decide_eq_true h.1) (ih h.2)

def shortest [DecidableEq V] (x : V) (xs : List V) : Bool :=
  trace g x xs && (xs.isEmpty || !within g (xs.length - 1) x)

theorem shortest_sound [DecidableEq V] {x : V} {xs : List V}
    (h : shortest g x xs = true) : Path g x xs.length ∧ ∀ k, Path g x k → xs.length ≤ k := by
  rw [shortest,Bool.and_eq_true,Bool.or_eq_true] at h
  refine ⟨trace_path g h.1,?_⟩
  intro k p
  cases h.2 with
  | inl e => simp only [List.isEmpty_iff.mp e,List.length_nil,Nat.zero_le]
  | inr e =>
    by_cases bad : xs.length ≤ k
    · exact bad
    have found := (within_iff g (xs.length - 1) x).mpr ⟨k,Nat.le_sub_one_of_lt (Nat.lt_of_not_ge bad),p⟩
    simp [found] at e

def impact : Spec where
  Input := V
  pre _ := True
  Out _ := List V
  post x xs := Path g x xs.length ∧ ∀ k, Path g x k → xs.length ≤ k

def checker [DecidableEq V] : (impact g).Checker where
  Witness _ _ := Unit
  test x xs _ := shortest g x xs
  sound _ _ _ _ := shortest_sound g

/-- A clean region must be closed under *every* incoming edge. This proves
    absence at arbitrary depth, including cycles. Fuel exhaustion cannot do so. -/
structure Barrier (keep : V → Prop) : Prop where
  localOK : ∀ x, keep x → g.flagged x = false
  closed : ∀ x, keep x → ∀ y ∈ g.parents x, keep y

theorem excluded {keep : V → Prop} (safe : Barrier g keep) {x n}
    (p : Path g x n) : ¬ keep x := by
  induction p with
  | root f =>
    intro h
    rw [safe.localOK _ h] at f
    cases f
  | step m _ ih => exact fun h => ih (safe.closed _ h _ m)

def closedRegion [DecidableEq V] (region : List V) : Bool :=
  region.all fun x => !g.flagged x && (g.parents x).all fun y => decide (y ∈ region)

theorem closedRegion_iff [DecidableEq V] (region : List V) :
    closedRegion g region = true ↔ Barrier g (· ∈ region) := by
  simp only [closedRegion,List.all_eq_true,Bool.and_eq_true,Bool.not_eq_true',
    decide_eq_true_eq]
  exact ⟨fun h => ⟨fun x m => (h x m).1,fun x m => (h x m).2⟩,
    fun h x m => ⟨h.localOK x m,h.closed x m⟩⟩

/-- A fresh check can replace stale evidence. Only a closed region of unchanged
    records may still be used *without* that check. -/
theorem must_replay {old : V → Prop} (clean : Barrier g old) {x n}
    (changed : Path g x n) {fresh : V → Prop} (usable : old x ∨ fresh x) :
    fresh x := usable.resolve_left (excluded g clean changed)

/-- Unknown provenance and data that became available after selection both block use. -/
def exposure (parents : V → List V) (available : V → Option Nat)
    (forbidden : V → Bool) (cutoff : Nat) : Graph V where
  parents := parents
  flagged v := forbidden v || match available v with
    | none => true
    | some tick => decide (cutoff < tick)

theorem admitted_at {parents : V → List V} {available : V → Option Nat}
    {forbidden : V → Bool} {cutoff} {keep : V → Prop}
    (safe : Barrier (exposure parents available forbidden cutoff) keep) {x : V}
    (h : keep x) : forbidden x = false ∧ ∃ t, available x = some t ∧ t ≤ cutoff := by
  have ok := safe.localOK x h
  cases e : available x with
  | none => simp [exposure,e] at ok
  | some t =>
    simp [exposure,e] at ok
    exact ⟨ok.1,t,rfl,ok.2⟩

/-- Enumerate obligations from the independent writer inventory, never from successful runs. -/
def gaps (writers : List V) (cleared : V → Bool) : List V :=
  writers.filter fun w => !cleared w

theorem missing_iff (writers : List V) (cleared : V → Bool) (w : V) :
    w ∈ gaps writers cleared ↔ w ∈ writers ∧ cleared w = false := by
  simp [gaps]

theorem covered (writers : List V) (cleared : V → Bool) :
    gaps writers cleared = [] ↔ ∀ w ∈ writers, cleared w = true := by
  simp [gaps,List.filter_eq_nil_iff]

namespace Cases

/-- 0 is the decision, 1 a fitted scaler, 2 the correction. 3 is a clean cycle. -/
def inputs : Nat → List Nat
  | 0 => [1,3]
  | 1 => [2]
  | 3 => [3]
  | _ => []

def snapshot (t : Nat) : Graph Nat :=
  exposure inputs (fun x => if x = 2 then some t else some 8) (fun _ => false) 12

theorem late : shortest (snapshot 15) 0 [1,2] = true ∧ within (snapshot 15) 1 0 = false ∧
    shortest (snapshot 15) 0 [3,2] = false := by decide

theorem onTime : Barrier (snapshot 12) (fun _ => True) := by
  constructor
  · intro x _
    by_cases h : x = 2 <;> simp [snapshot,exposure,h]
  · exact fun _ _ _ _ => trivial

theorem cycle : closedRegion (snapshot 15) [3] = true ∧
    closedRegion (snapshot 15) [0,1,2,3] = false ∧
    closedRegion (snapshot 12) [0,1,2,3] = true ∧
    closedRegion (snapshot 12) [0,1,3] = false := by decide

theorem repairWriter : gaps [0,1,2] (fun w => decide (w < 2)) = [2] ∧
    gaps [0,1,2] (fun w => decide (w < 3)) = [] := by decide
end Cases
end NyeStack.Support
