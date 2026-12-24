import Erasure
import Slate

/-!
Assess a removal on ordered observation records. All three branches have
an independently identified common start and keep the same right to
search. The graph records either proof or discovery dependencies, as
declared by the observer. No empirical interpretation is implicit.
-/
namespace NyeStack.Intervention
open Erasure Slate
set_option genInjectivity false

structure Cut where
  roots : List Nat
  edges : List Edge
  trail : List Edge

def affected (c : Cut) := finish c.roots c.trail

structure Branch where
  row : Response
  scan : Nat
  packet : Nat
  total : Nat

structure Trial where
  slot : Slot
  sunk : Nat
  split : Cut
  hold : Branch
  drop : Branch
  control : Branch
  earlier : Bool
  regenerated : Bool

abbrev Paid (t : Trial) (b : Branch) :=
  b.total = t.sunk + b.scan + b.packet + b.row.paid ∧ b.total ≤ t.slot.budget

def within (t : Trial) (b : Branch) :=
  valid t.slot b.row && decide (Paid t b)

def answered (b : Branch) := (replay b.row).current.isSome

def eligible (t : Trial) :=
  certify t.split.roots t.split.edges t.split.trail &&
  within t t.hold && within t t.drop && within t t.control

def evidence (t : Trial) :=
  Acquisition.credit (has t.slot.target (affected t.split)) (answered t.hold)
    (answered t.drop) (answered t.control) (replay t.drop.row).attempted
    (t.earlier || t.regenerated || (replay t.drop.row).recovered)

def credit (t : Trial) := eligible t && evidence t

theorem cost (t : Trial) (b : Branch) (h : within t b = true) :
    b.total = t.sunk + b.scan + b.packet + Acquisition.spent b.row.steps ∧
    b.total ≤ t.slot.budget := by
  obtain ⟨a,c⟩ := (Slate.both _ _).mp h
  obtain ⟨e,p⟩ := (of_decide_eq_true c : Paid t b)
  exact ⟨e.trans (congrArg (t.sunk + b.scan + b.packet + ·)
    (fullCost _ _ ((admittedRow _ _).mp a)).1),p⟩

theorem allCharged (t : Trial) (h : eligible t = true) :
    within t t.hold = true ∧ within t t.drop = true ∧ within t t.control = true := by
  obtain ⟨p,c⟩ := (Slate.both _ _).mp h
  obtain ⟨q,d⟩ := (Slate.both _ _).mp p
  exact ⟨((Slate.both _ _).mp q).2,d,c⟩

theorem reached (t : Trial) (h : credit t = true) :
    Affected t.split.roots t.split.edges t.slot.target := by
  obtain ⟨ok,e⟩ := (Slate.both _ _).mp h
  have path := ((Acquisition.criterion _ _ _ _ _ _).mp e).1
  have cert := ((Slate.both _ _).mp ((Slate.both _ _).mp ((Slate.both _ _).mp ok).1).1).1
  exact (correct _ _ _ cert _).mp ((found _ _).mp path)

theorem onlyFalse (p q : Bool) (h : (p || q) = false) : p = false ∧ q = false := by
  cases p <;> cases q <;> first | contradiction | exact ⟨rfl,rfl⟩

theorem specific (t : Trial) (h : credit t = true) :
    answered t.hold = true ∧ answered t.drop = false ∧ answered t.control = true ∧
    (replay t.drop.row).attempted = true ∧ t.earlier = false ∧ t.regenerated = false ∧
    (replay t.drop.row).recovered = false := by
  obtain ⟨_,a,b,c,d,e⟩ := (Acquisition.criterion _ _ _ _ _ _).mp ((Slate.both _ _).mp h).2
  obtain ⟨x,y⟩ := onlyFalse _ _ e
  exact ⟨a,b,c,d,(onlyFalse _ _ x).1,(onlyFalse _ _ x).2,y⟩

theorem cheaperNotNecessary (t : Trial) (survived : answered t.drop = true)
    (_h : t.hold.total < t.drop.total) : credit t ≠ true :=
  fun h => Bool.false_ne_true ((specific t h).2.1.symm.trans survived)

theorem alternative (t : Trial) (replaced : t.regenerated = true) : credit t ≠ true :=
  fun h => Bool.false_ne_true ((specific t h).2.2.2.2.2.1.symm.trans replaced)

def bothRequired (ps : List Panel) (t : Trial) := review ps && credit t

theorem combined (ps : List Panel) (t : Trial) (h : bothRequired ps t = true) :
    (∀ p ∈ ps, Supports p) ∧ Affected t.split.roots t.split.edges t.slot.target ∧
    answered t.drop = false := by
  obtain ⟨x,y⟩ := (Slate.both _ _).mp h
  exact ⟨((independent ps).mp x).2,reached t y,(specific _ y).2.1⟩

/-- A switch of accounting can reverse cost order on the same two outcomes. -/
theorem turnover {a b moreA moreB : Nat} (l : a < b) (h : b + moreB < a + moreA) :
    ¬(∀ x y : Nat, a + x < b + y ↔ a < b) :=
  fun ok => Nat.not_lt_of_ge (Nat.le_of_lt h) ((ok moreA moreB).mpr l)

end NyeStack.Intervention
