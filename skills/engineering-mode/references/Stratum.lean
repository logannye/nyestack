import LinearMass
/-!
A stratum is measured on a common event scale. The input keeps the
observed treatment count, potential outcome total among those treated
and total under intervention separate. Consistency and exchangeability
are premises. An absent treatment arm does not determine a rate.
-/
namespace NyeStack.Stratum
set_option genInjectivity false
open LinearMass Weighted

structure Cell where
  population : Nat
  assigned : Nat
  seen : Nat
  treatedPotential : Nat
  populationPotential : Nat
  rate : Nat

structure Linked (s : Nat) (x : Cell) : Prop where
  allocated : x.assigned ≤ x.population
  observed : x.seen ≤ x.assigned
  possible : x.populationPotential ≤ x.population
  consistent : x.seen = x.treatedPotential
  comparable : x.treatedPotential * x.population = x.assigned * x.populationPotential
  scale : x.assigned * x.rate = s * x.seen

theorem cell {s : Nat} {x : Cell} (h : Linked s x) (support : 0 < x.assigned) :
    x.population * x.rate = s * x.populationPotential := by
  have step : x.assigned * (x.population * x.rate) = x.assigned * (s * x.populationPotential) := by
    rw [Nat.mul_comm x.population,← regroup,h.scale,regroup,h.consistent,h.comparable,
      ← regroup s,Nat.mul_comm s x.assigned,regroup]
  exact Nat.le_antisymm (Nat.le_of_mul_le_mul_left (Nat.le_of_eq step) support)
    (Nat.le_of_mul_le_mul_left (Nat.le_of_eq step.symm) support)

def weighted (n : Nat) (data : Nat → Cell) :=
  total counts n (fun i => (data i).population * (data i).rate)

def forced (n : Nat) (data : Nat → Cell) :=
  total counts n (fun i => (data i).populationPotential)

theorem adjust (n s : Nat) (data : Nat → Cell)
    (h : ∀ i, i < n → Linked s (data i)) (overlap : ∀ i, i < n → 0 < (data i).assigned) :
    weighted n data = s * forced n data :=
  (LinearMass.agree counts n _ (fun i => s * (data i).populationPotential)
    (fun i lt => cell (h i lt) (overlap i lt))).trans
    (LinearMass.times counts n s (fun i => (data i).populationPotential)).symm

def hidden : Nat → Cell
  | 0 => ⟨40,10,2,2,8,2⟩
  | _+1 => ⟨80,60,48,48,64,8⟩
def shown : Nat → Cell
  | 0 => ⟨40,30,12,12,16,4⟩
  | _+1 => ⟨80,20,18,18,72,9⟩

theorem standardized :
    weighted 2 hidden = 10 * forced 2 hidden ∧ weighted 2 shown = 10 * forced 2 shown ∧
    forced 2 hidden = 72 ∧ forced 2 shown = 88 ∧ (88-72:Nat)*15 = 2*120 ∧
    (30:Nat)*70 < 50*50 := by
  refine ⟨adjust 2 10 hidden ?_ ?_,adjust 2 10 shown ?_ ?_,rfl,rfl,rfl,by decide⟩
  · intro i _
    cases i with
    | zero => constructor <;> decide
    | succ => exact (by constructor <;> decide : Linked 10 (hidden 1))
  · intro i _
    cases i <;> exact Nat.zero_lt_succ _
  · intro i _
    cases i with
    | zero => constructor <;> decide
    | succ => exact (by constructor <;> decide : Linked 10 (shown 1))
  · intro i _
    cases i <;> exact Nat.zero_lt_succ _

def absent (p : Nat) := Cell.mk 40 0 0 0 p 0

theorem missing :
    Linked 10 (absent 0) ∧ Linked 10 (absent 40) ∧
    (absent 0).seen = (absent 40).seen ∧ ¬0 < (absent 40).assigned ∧
    (absent 40).population * (absent 40).rate ≠ 10 * (absent 40).populationPotential ∧
    64 + (absent 0).populationPotential < forced 2 shown ∧
    forced 2 shown < 64 + (absent 40).populationPotential := by
  refine ⟨?_,?_,rfl,by decide,by decide,by decide,by decide⟩
  all_goals constructor <;> first | rfl | decide

end NyeStack.Stratum
