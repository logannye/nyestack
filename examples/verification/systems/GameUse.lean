import SafetyGame

/-! The four states, two action labels and nine permitted edges in the
finite viability exercise. Only the first state has a sustainable action. -/
namespace NyeStack.GameUse
open SafetyGame
set_option genInjectivity false

inductive State where
  | ready | committed | trap | failed

open State
inductive Edge : State → Bool → State → Prop where
  | start : Edge ready false committed
  | wait : Edge ready false ready
  | hold : Edge ready true ready
  | next : Edge committed false trap
  | loop : Edge committed true committed
  | stop : Edge committed true failed
  | stay : Edge trap false trap
  | fall : Edge trap false failed
  | endStep : Edge failed false failed

def game : Game State Bool := ⟨fun x => x ≠ failed,Edge⟩
def kernel : State → Bool
  | ready => true
  | committed | trap | failed => false
def choice (_ : State) := true
def rank : State → Nat
  | committed => 2
  | trap => 1
  | ready | failed => 0

theorem available (s : State) : ∃ a t, game.move s a t := by
  cases s
  · exact ⟨true,ready,Edge.hold⟩
  · exact ⟨false,trap,Edge.next⟩
  · exact ⟨false,failed,Edge.fall⟩
  · exact ⟨false,failed,Edge.endStep⟩

theorem keeps : Keeps game kernel choice := by
  intro s h
  cases s
  · refine ⟨(fun e => nomatch e),⟨ready,Edge.hold⟩,?_⟩
    intro t edge
    change Edge ready true t at edge
    cases edge
    rfl
  all_goals cases h

theorem losing : Descent game kernel rank := by
  intro s outside safe a enabled
  cases s with
  | ready => cases outside
  | failed => exact False.elim (safe rfl)
  | committed =>
    cases a
    · exact ⟨trap,Edge.next,rfl,Nat.le_refl 2⟩
    · exact ⟨failed,Edge.stop,rfl,show 0 < 2 by decide⟩
  | trap =>
    cases a
    · exact ⟨failed,Edge.fall,rfl,Nat.le_refl 1⟩
    · obtain ⟨t,h⟩ := enabled
      change Edge trap true t at h
      cases h

theorem onlyReady (s : State) : wins game s ↔ s = ready := by
  apply Iff.trans (certify game kernel choice rank keeps losing s).symm
  cases s
  · exact ⟨fun _ => rfl,fun _ => rfl⟩
  all_goals exact ⟨(fun h => nomatch h),fun h => nomatch h⟩

theorem oneReply :
    game.safe committed ∧ game.move committed true committed ∧ ¬wins game committed :=
  ⟨(fun e => nomatch e),Edge.loop,fun h => nomatch (onlyReady _).mp h⟩

end NyeStack.GameUse
