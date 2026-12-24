import Observation

/-!
Receipt history for a single formal question. A payer retains the sunk
prefix even if the receiver must start over. The terminal and the observed
acquisition history support different readouts.
-/
namespace NyeStack.Acquisition
open Observation
set_option genInjectivity false

structure Charge where
  reservation : Nat
  transport : Nat
  checking : Nat
  journal : Nat

def price (c : Charge) := c.reservation + c.transport + c.checking + c.journal

inductive Effect where
  | skipped
  | rejected
  | acquired (version : Nat)
  | withdrawn
  | restored (version : Nat)

structure Step where
  effect : Effect
  bill : Charge
  safe : Bool

structure Ledger where
  current : Option Nat
  attempted : Bool
  recovered : Bool
  violationSeen : Bool
  cost : Nat
  count : Nat

def empty : Ledger := ⟨none,false,false,false,0,0⟩

def effect (a : Effect) (s : Ledger) : Ledger :=
  match a with
  | .skipped => s
  | .rejected => {s with attempted := true}
  | .acquired n => {s with current := some n, attempted := true}
  | .withdrawn => {s with current := none}
  | .restored n => {s with current := some n, attempted := true, recovered := true}

def debit (s : Ledger) (e : Step) : Ledger :=
  { effect e.effect s with
    violationSeen := s.violationSeen || !e.safe
    cost := s.cost + price e.bill
    count := s.count + 1}

def run (s : Ledger) (steps : List Step) := steps.foldl debit s

def spent : List Step → Nat
  | [] => 0
  | e :: xs => price e.bill + spent xs

theorem allPaid (s : Ledger) (xs : List Step) :
    (run s xs).cost = s.cost + spent xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons e ys ih =>
    exact (ih (debit s e)).trans (Nat.add_assoc _ _ _)

theorem allCounted (s : Ledger) (xs : List Step) :
    (run s xs).count = s.count + xs.length := by
  induction xs generalizing s with
  | nil => rfl
  | cons e ys ih =>
    exact (ih (debit s e)).trans
      ((Nat.add_assoc _ _ _).trans (congrArg (s.count + ·) (Nat.add_comm 1 ys.length)))

theorem join (s : Ledger) (xs ys : List Step) :
    run s (xs ++ ys) = run (run s xs) ys := by
  induction xs generalizing s with
  | nil => rfl
  | cons e _ ih => exact ih (debit s e)

theorem noAmnesty (s : Ledger) (xs : List Step) (h : s.violationSeen = true) :
    (run s xs).violationSeen = true := by
  induction xs generalizing s with
  | nil => exact h
  | cons e _ ih =>
    apply ih
    change (s.violationSeen || !e.safe) = true
    rw [h]
    rfl

theorem violation (s : Ledger) (xs ys : List Step) (e : Step) (h : e.safe = false) :
    (run s (xs ++ e :: ys)).violationSeen = true := by
  rw [join]
  apply noAmnesty (debit (run s xs) e) ys
  change ((run s xs).violationSeen || !e.safe) = true
  rw [h]
  cases (run s xs).violationSeen <;> rfl

theorem billedFailure (s : Ledger) (c : Charge) (xs : List Step) :
    (run s (⟨.rejected,c,true⟩ :: xs)).cost = s.cost + (price c + spent xs) :=
  allPaid _ _

/-- Rechecking the retained material charges the prefix, scan and packet exactly once.
The surviving terminal comes from separate evidence. Old safety failures remain visible. -/
def restart (s : Ledger) (scan retained : Nat) (survivor : Option Nat) : Ledger :=
  ⟨survivor,false,false,s.violationSeen,s.cost + scan + retained,s.count⟩

theorem restartPrice (s : Ledger) (xs ys : List Step) (scan packet : Nat) (v : Option Nat) :
    (run (restart (run s xs) scan packet v) ys).cost =
      s.cost + spent xs + scan + packet + spent ys := by
  rw [allPaid]
  change (run s xs).cost + scan + packet + spent ys = _
  rw [allPaid]

theorem historyMatters (k : Nat) (c : Charge) :
    ¬ ∃ r, Works (exactTask (fun _ : List Step => True)
      (fun xs => (run empty xs).current) (fun xs => (run empty xs).recovered)) r := by
  apply separate [⟨.acquired k,c,true⟩] [⟨.restored k,c,true⟩] trivial trivial rfl
  exact Bool.false_ne_true

theorem skipIsDifferent (c : Charge) :
    ¬ ∃ r, Works (exactTask (fun _ : List Step => True)
      (fun xs => ((run empty xs).current,(run empty xs).cost,(run empty xs).count))
      (fun xs => (run empty xs).attempted)) r := by
  apply separate [⟨.skipped,c,true⟩] [⟨.rejected,c,true⟩] trivial trivial rfl
  exact Bool.false_ne_true

/-- A scoped intervention predicate, after checking the identities, matched cuts,
permissions, accounting and completeness of each independent history. -/
def credit (path held cut control tried returned : Bool) :=
  path && held && !cut && control && tried && !returned

theorem criterion (p h c n t r : Bool) :
    credit p h c n t r = true ↔
    p = true ∧ h = true ∧ c = false ∧ n = true ∧ t = true ∧ r = false := by
  constructor
  · intro ok
    cases p <;> cases h <;> cases c <;> cases n <;> cases t <;> cases r <;>
      first | contradiction | exact ⟨rfl,rfl,rfl,rfl,rfl,rfl⟩
  · rintro ⟨rfl,rfl,rfl,rfl,rfl,rfl⟩
    rfl

theorem retried (p h c n t : Bool) : credit p h c n t true ≠ true :=
  fun ok => Bool.false_ne_true ((criterion _ _ _ _ _ _).mp ok).2.2.2.2.2.symm

theorem noAttempt (p h c n r : Bool) : credit p h c n false r ≠ true :=
  fun ok => Bool.false_ne_true ((criterion _ _ _ _ _ _).mp ok).2.2.2.2.1

theorem alternate (p h n t r : Bool) : credit p h true n t r ≠ true :=
  fun ok => Bool.false_ne_true ((criterion _ _ _ _ _ _).mp ok).2.2.1.symm

end NyeStack.Acquisition
