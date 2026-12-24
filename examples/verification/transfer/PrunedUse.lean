import Partition
import Restart
import AttemptBudget

/-!
A receiver chooses one immutable library and one order of attempts.
An attempt identifier names one deterministic call and tariff in that view.
The reader has no effect on the library, log, or set of grants.
-/
namespace NyeStack.PrunedUse
set_option genInjectivity false
open Partition Restart AttemptBudget

variable {R : Type}
abbrev Part (R : Type) := Map Nat (List R)

def decoded (parts : List (Part R)) (allow : Nat → Prop) : Page Nat R :=
  ⟨collect parts,allow⟩

def agrees (work : Nat → List R) (allow : Nat → Prop) (k : Nat) (rs : List R) :=
  allow k → work k = rs

theorem combine (parts : List (Part R)) (work : Nat → List R) (allow : Nat → Prop)
    (apart : Separated parts) (ok : PerPart (agrees work allow) parts) :
    Sound (decoded parts allow) work :=
  fun k rows g h => (complete parts _ apart).mpr ok k rows h g

/-- Report obtainable rows and accounting separately. A cached negative answer
can discharge work, but creates no rows. -/
theorem resume (parts : List (Part R)) (work : Nat → List R) (allow : Nat → Prop)
    (apart : Separated parts) (ok : PerPart (agrees work allow) parts)
    (live : R → Prop) (skipAt : Nat → Bool)
    (authorized : ∀ k, skipAt k = true → Skip (decoded parts allow) live k)
    (order : List Nat) (p : Policy) (cap : Nat) (prior out : Book)
    (funded : admit p cap prior (prune skipAt order) = some out) :
    (∀ r, Ready live work order r ↔ Ready live work (prune skipAt order) r) ∧
    out.paid = prior.paid + fresh (charge p) prior.seen (prune skipAt order) ∧
    out.settled = prior.settled + fresh (credit p) prior.seen (prune skipAt order) ∧
    out.paid ≤ cap :=
  ⟨preserve (combine parts work allow apart ok) skipAt authorized order,
    restart p cap prior out _ funded⟩

def negative : Part Nat := fun k => if decide (k = 0) then some [] else none
def workAt : Nat → List Nat
  | 0 => []
  | n+1 => [n]
def grant (_ : Nat) := True
def skipMiss (k : Nat) := decide (k = 0)
def absent (_ : Nat) := False

theorem distinct : Separated [negative] := ⟨(fun _ _ _ _ h => nomatch h),trivial⟩

theorem aligned : PerPart (agrees workAt grant) [negative] := by
  refine ⟨?_,trivial⟩
  intro k rs h _
  unfold negative at h
  split at h
  · rename_i yes
    have equal := of_decide_eq_true yes
    cases equal
    exact Option.some.inj h
  · cases h

theorem allowed (k : Nat) (e : skipMiss k = true) :
    Skip (decoded [negative] grant) absent k := by
  have eq : k = 0 := of_decide_eq_true e
  cases eq
  exact ⟨trivial,miss absent⟩

theorem receipt :
    (∀ r, Ready absent workAt [0,1,1] r ↔ Ready absent workAt [1,1] r) ∧
    (step policy empty 1).paid = 2 ∧ (step policy empty 1).settled = 1 := by
  have h := resume [negative] workAt grant distinct aligned absent skipMiss allowed
    [0,1,1] policy 2 empty (step policy empty 1) rfl
  exact ⟨h.1,h.2.1,h.2.2.1⟩

theorem eraseUnknown : Ready absent workAt [1] 0 ∧ ¬Ready absent workAt [] 0 :=
  ⟨.inr ⟨1,.head _,.head _⟩,by
    rintro (h|⟨_,m,_⟩)
    · exact h
    · cases m⟩

end NyeStack.PrunedUse
