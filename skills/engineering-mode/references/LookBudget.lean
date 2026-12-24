import Weighted
/-!
One law governs the full sample path, including attempts and restarts.
An entry names a false rejection event and its marginal budget in ticks
of that law. No independence assumption or choice of stopping rule is
used. Coverage of the actual error event is a separate premise.
-/
namespace NyeStack.LookBudget
set_option genInjectivity false
open Weighted

variable {S : Type}
abbrev Event (S : Type) := S → Bool

def amount (rows : Rows S) (f : Event S) := integral (fun x => score (f x)) rows

theorem covered (rows : Rows S) (f g : Event S)
    (h : ∀ x, f x = true → g x = true) : amount rows f ≤ amount rows g := by
  induction rows with
  | nil => exact Nat.le_refl _
  | cons r rs ih =>
    obtain ⟨x,w⟩ := r
    apply Nat.add_le_add _ ih
    apply Nat.mul_le_mul_left
    change score (f x) ≤ score (g x)
    cases e : f x with
    | false => exact Nat.zero_le _
    | true => rw [h x e]; exact Nat.le_refl _

theorem either (rows : Rows S) (f g : Event S) :
    amount rows (fun x => f x || g x) ≤ amount rows f + amount rows g := by
  induction rows with
  | nil => exact Nat.le_refl _
  | cons r rs ih =>
    obtain ⟨x,w⟩ := r
    change w * score (f x || g x) + amount rs _ ≤
      w * score (f x) + amount rs f + (w * score (g x) + amount rs g)
    rw [Nat.add_assoc,← Nat.add_assoc (amount rs f),Nat.add_comm (amount rs f),
        Nat.add_assoc (w*score (g x)),← Nat.add_assoc]
    apply Nat.add_le_add _ ih
    rw [← Nat.mul_add]
    apply Nat.mul_le_mul_left
    cases f x <;> cases g x <;> decide

structure Look (S : Type) where
  rejects : Event S
  charge : Nat

def anyError : List (Look S) → Event S
  | [] => fun _ => false
  | l :: rest => fun x => l.rejects x || anyError rest x

def cost : List (Look S) → Nat
  | [] => 0
  | l :: rest => l.charge + cost rest

def valid (p : Law S) : List (Look S) → Prop
  | [] => True
  | l :: rest => amount p.rows l.rejects ≤ l.charge ∧ valid p rest

theorem never (rows : Rows S) : amount rows (fun _ => false) = 0 := by
  induction rows with
  | nil => rfl
  | cons a rs ih =>
    obtain ⟨x,w⟩ := a
    exact (Nat.zero_add _).trans ih

theorem union (p : Law S) (ledger : List (Look S)) (h : valid p ledger) :
    amount p.rows (anyError ledger) ≤ cost ledger := by
  induction ledger with
  | nil => exact Nat.le_of_eq (never p.rows)
  | cons l rest ih =>
    exact Nat.le_trans (either p.rows l.rejects (anyError rest)) (Nat.add_le_add h.1 (ih h.2))

theorem control (p : Law S) (ledger : List (Look S)) (actual : Event S) (alpha : Nat)
    (h : valid p ledger) (all : ∀ x, actual x = true → anyError ledger x = true)
    (budget : cost ledger ≤ alpha) : amount p.rows actual ≤ alpha :=
  Nat.le_trans (covered _ _ _ all) (Nat.le_trans (union p ledger h) budget)

/-- A tight joint law for three looks costing 1, 1, 2 out of 80.
    A further disjoint restart can consume one additional tick. -/
def joint : Law Nat := ⟨[(0,1),(1,1),(2,2),(3,1),(4,75)],by decide⟩
def looks : List (Look Nat) := [⟨(· == 0),1⟩,⟨(· == 1),1⟩,⟨(· == 2),2⟩]
def fourth : Look Nat := ⟨(· == 3),1⟩

theorem spent :
    mass joint.rows = 80 ∧ amount joint.rows (anyError looks) ≤ 4 ∧
    amount joint.rows (anyError looks) = 4 :=
  ⟨rfl,control joint looks _ 4 ⟨by decide,by decide,by decide,True.intro⟩
     (fun _ h => h) (Nat.le_refl _),rfl⟩

theorem omitted :
    valid joint (fourth :: looks) ∧
    amount joint.rows (anyError (fourth :: looks)) = 5 ∧
    ¬(∀ x, anyError (fourth :: looks) x = true → anyError looks x = true) :=
  ⟨⟨by decide,by decide,by decide,by decide,True.intro⟩,rfl,fun h => nomatch h 3 rfl⟩

end NyeStack.LookBudget
