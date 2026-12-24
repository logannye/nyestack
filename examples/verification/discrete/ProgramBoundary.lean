import Lifetime
import Ownership

/-! Program observations for one fixed buffer layout and a single flag.
Independent of the Python event parser. -/
namespace NyeStack.ProgramBoundary
set_option genInjectivity false
open Lifetime

def readOK (i n : Nat) :=
  decide (0 < n ∧ i % 2 = 0 ∧ n % 2 = 0 ∧ i+n ≤ 6)

def layout (i n : Nat) :=
  Trace 6 start [.borrow 0,.cancel,.read 0 i n,.done 0,.release] .freed

theorem readCriterion (i n : Nat) :
    readOK i n = true ↔ 0 < n ∧ i % 2 = 0 ∧ n % 2 = 0 ∧ layout i n := by
  constructor
  · intro h
    obtain ⟨p,q,s,b⟩ := of_decide_eq_true h
    exact ⟨p,q,s,.more .issue (.more .close (.more (.observe rfl b) (.more (.finish rfl)
      (.more (.free (by intro k; unfold Lifetime.set; split <;> rfl)) .stop))))⟩
  · rintro ⟨p,q,s,h⟩
    obtain ⟨_,_,_,_,_,b,_⟩ := safety (before := [.borrow 0,.cancel]) (after := [.done 0,.release])
      (cap := 8) (by decide) 0 i n h
    exact decide_eq_true ⟨p,q,s,b⟩

theorem zeroWidth : layout 2 0 ∧ readOK 2 0 = false :=
  ⟨.more .issue (.more .close (.more (.observe rfl (by decide)) (.more (.finish rfl)
    (.more (.free (by intro k; unfold Lifetime.set; split <;> rfl)) .stop)))),rfl⟩

open Ownership
def order (release acquire : Bool) : Orders := ⟨release,fun _ => acquire,fun _ => true⟩

def synchronized (release acquire : Bool) := release && acquire

theorem isolated {r a : Bool} (off : synchronized r a = false)
    {x y : Event} (p : HB (order r a) x y) : localWriter x = localWriter y := by
  induction p with
  | writer => rfl
  | reader => rfl
  | sync rel acq _ =>
    change r = true at rel
    change a = true at acq
    rw [rel,acq] at off
    cases off
  | trans _ _ h t => exact h.trans t

theorem orderCriterion (r a : Bool) :
    synchronized r a = true ↔
      ∀ seen, Coherent (order r a) seen → ∀ i, seen i = true := by
  constructor
  · intro h seen ok i
    have e : r = true ∧ a = true := by cases r <;> cases a <;> first | exact ⟨rfl,rfl⟩ | cases h
    exact publication _ seen ok i e.1 e.2 rfl
  · intro h
    cases eq : synchronized r a with
    | true => rfl
    | false =>
      have counter : Coherent (order r a) (fun _ => false) :=
        fun _ p => (Bool.false_ne_true (isolated eq p).symm).elim
      exact (Bool.false_ne_true (h _ counter 0)).elim

theorem missingAcquire : ¬ ∀ seen, Coherent (order true false) seen → ∀ i, seen i = true :=
  fun h => Bool.false_ne_true ((orderCriterion true false).mpr h)

end NyeStack.ProgramBoundary
