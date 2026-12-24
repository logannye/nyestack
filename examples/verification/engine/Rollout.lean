import Slate

/-! Frozen questions, matched alternatives and the limits of a final score. -/
namespace NyeStack.Rollout
open Acquisition Slate
set_option genInjectivity false

def slot (id : Nat) : Slot := ⟨id,id + 100,5,12,20⟩
def complete (id : Nat) (rate : Nat := 1) : Response :=
  ⟨id,5,10,[⟨.acquired (id + 100),⟨rate,1,1,1⟩,true⟩], rate + 3, 1⟩

def lost (id : Nat) : Response :=
  ⟨id,5,10,[⟨.rejected,⟨3,1,1,1⟩,true⟩],6,1⟩

def gain : Panel :=
  ⟨[slot 0,slot 1],[complete 0, complete 1],[complete 0,lost 1],.answers,0⟩

def cheaper : Panel :=
  ⟨[slot 0,slot 1],gain.proposed,[complete 0,complete 1 5],.cost,3⟩

def erased : Panel := {gain with proposed := [complete 0]}
def tie : Panel := {gain with reference := gain.proposed}
def swapped : Panel := {gain with proposed := [complete 1,complete 0]}
def delayed : Panel := {gain with proposed := [complete 0,{complete 1 with finish := 21}]}

def falseEconomy : Response :=
  ⟨0,5,10,[⟨.rejected,⟨4,1,1,1⟩,true⟩,⟨.acquired 100,⟨1,1,1,1⟩,true⟩],4,2⟩

def corrected : Response := {falseEconomy with paid := 11}
def unapproved : Response :=
  {corrected with steps := [⟨.rejected,⟨4,1,1,1⟩,false⟩,⟨.acquired 100,⟨1,1,1,1⟩,true⟩]}

theorem fixed : review [gain,cheaper] = true := rfl
theorem separateBenefits : review [gain,tie] = false := rfl
theorem silentOmission : review [erased] = false := rfl
theorem outOfSequence : review [swapped] = false := rfl
theorem pastDeadline : review [delayed] = false := rfl
theorem missingCharge : valid (slot 0) falseEconomy = false ∧ valid (slot 0) corrected = true :=
  ⟨rfl,rfl⟩
theorem laterCorrection :
    (replay corrected).current = (replay unapproved).current ∧
    valid (slot 0) unapproved = false := ⟨rfl,rfl⟩

def trade : Panel :=
  ⟨[slot 0,slot 1,slot 2],[lost 0,complete 1,complete 2],
    [complete 0,lost 1,lost 2],.answers,0⟩

theorem aggregateTrap :
    benefit trade = true ∧ review [trade] = false := ⟨rfl,rfl⟩

theorem internalOnly : review [] = false := rfl

def ignored : Response :=
  ⟨0,5,10,[⟨.skipped,⟨0,0,0,0⟩,true⟩],0,1⟩

theorem noRewardForSkipping :
    review [⟨[slot 0,slot 1],[ignored,complete 1],[lost 0,complete 1],.cost,0⟩] = false :=
  rfl

theorem noRewardForNoAnswers :
    review [⟨[slot 0],[{lost 0 with steps := [⟨.rejected,⟨0,0,1,0⟩,true⟩],paid := 1}],
      [lost 0],.cost,0⟩] = false := rfl

theorem retainedCost :
    (totals gain.reference).paid = 10 ∧ (totals cheaper.reference).paid = 12 :=
  ⟨rfl,rfl⟩

theorem reuse {ps : List Panel} (p : Panel) (mem : p ∈ ps) (h : review ps = true) :
    (totals p.proposed).questions = (totals p.reference).questions := by
  obtain ⟨_,a,b,_⟩ := ((independent ps).mp h).2 p mem
  exact (denominator a).1.trans (denominator b).1.symm

end NyeStack.Rollout
