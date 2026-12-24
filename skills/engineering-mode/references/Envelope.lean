import Observation
import WordTransport

/-!
A finite formal model is presented by its entire relation between views
and readings. All thresholds quantify over arbitrary decoders. A verifier
checks a proposed lower envelope and a pair attaining the claimed width.
-/
namespace NyeStack.Envelope
open Observation WordTransport
set_option genInjectivity false

variable {U : Type} (unitId : U)
abbrev Row := Nat × Nat

def task (rows : List Row) (cap : Nat) : Task Row Nat (Reading unitId) where
  allowed x := x ∈ rows
  see x := x.1
  accepts x z := Lower ⟨x.2⟩ z cap

def covers (decode : Nat → Nat) (cap : Nat) (x : Row) : Bool :=
  decide (decode x.1 ≤ x.2 ∧ x.2 ≤ decode x.1 + cap)

def check (d : Nat → Nat) (cap : Nat) : List Row → Bool
  | [] => true
  | x :: xs => covers d cap x && check d cap xs

theorem both (p q : Bool) : (p && q) = true ↔ p = true ∧ q = true := by
  cases p
  · exact ⟨(fun h => nomatch h), fun h => h.1⟩
  · exact ⟨fun h => ⟨rfl,h⟩, fun h => h.2⟩

theorem cancel (x a b : Nat) (h : x + a ≤ x + b) : a ≤ b := by
  induction x with
  | zero =>
    rw [Nat.zero_add, Nat.zero_add] at h
    exact h
  | succ x ih =>
    rw [Nat.succ_add, Nat.succ_add] at h
    exact ih (Nat.le_of_succ_le_succ h)

theorem everywhere (d : Nat → Nat) (cap : Nat) (rows : List Row) :
    check d cap rows = true ↔ ∀ x ∈ rows, covers d cap x = true := by
  induction rows with
  | nil => exact ⟨(fun _ _ m => nomatch m), fun _ => rfl⟩
  | cons a xs ih =>
    constructor
    · intro h x m
      have pair := (both (covers d cap a) (check d cap xs)).mp h
      cases m with
      | head => exact pair.1
      | tail _ rest => exact ih.mp pair.2 x rest
    · intro h
      exact (both _ _).mpr ⟨h a (.head _), ih.mpr (fun x m => h x (.tail _ m))⟩

theorem interval (y z : Nat) (n : Nat) :
    Lower (u:=unitId) ⟨y⟩ ⟨z⟩ n ↔ z ≤ y ∧ y ≤ z + n := by
  constructor
  · rintro ⟨k,eq,le⟩
    change y = z + k at eq
    rw [eq]
    exact ⟨Nat.le_add_right _ _,Nat.add_le_add_left le z⟩
  · rintro ⟨a,b⟩
    obtain ⟨k,h⟩ := Nat.le.dest a
    exact ⟨k,h.symm,cancel z k n (Nat.le_trans (Nat.le_of_eq h) b)⟩

def decoder (rows : List Row) (cap : Nat) (d : Nat → Nat)
    (cert : check d cap rows = true) : Decoder (task unitId rows cap) where
  run i := ⟨d i⟩
  valid x h := (interval unitId x.2 (d x.1) cap).mpr
    (of_decide_eq_true ((everywhere d cap rows).mp cert x h))

theorem necessary (rows : List Row) (key low high cap : Nat)
    (a : (key,low) ∈ rows) (b : (key,high) ∈ rows)
    (r : Nat → Reading unitId) (h : Works (task unitId rows cap) r) :
    high ≤ low + cap := by
  have small := ((interval unitId low (r key).value cap).mp (h _ a)).1
  have large := ((interval unitId high (r key).value cap).mp (h _ b)).2
  exact Nat.le_trans large (Nat.add_le_add_right small cap)

theorem minimum (rows : List Row) (key low width : Nat)
    (a : (key,low) ∈ rows) (b : (key,low + width) ∈ rows)
    (d : Nat → Nat) (cert : check d width rows = true) (cap : Nat) :
    (∃ r, Works (task unitId rows cap) r) ↔ width ≤ cap := by
  constructor
  · rintro ⟨r,h⟩
    exact cancel low _ _ (necessary unitId rows key low _ cap a b r h)
  · intro budget
    let r := decoder unitId rows width d cert
    refine ⟨r.run,?_⟩
    intro x h
    obtain ⟨i,e,le⟩ := r.valid x h
    exact ⟨i,e,Nat.le_trans le budget⟩

end NyeStack.Envelope
