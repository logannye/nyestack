import Survey
import Regulation
import LinearBounds
import ObservationPolicy

/-! Reuse the existing independent finite receivers at unchanged statements. -/
namespace NyeStack.Calibration
open Linear Linear.Examples

section
-- Construct closed rational literals with denominator one and a checked reduction proof.
local instance literal0 : OfNat Rat 0 := ⟨{num := 0}⟩
local instance literal1 : OfNat Rat 1 := ⟨{num := 1}⟩
local instance literal2 : OfNat Rat 2 := ⟨{num := 2}⟩
local instance literal6 : OfNat Rat 6 := ⟨{num := 6}⟩

/-- Restrict the survey to total source weight six. The continuous relaxation
    has the same extrema for the first count. The sets of states differ. -/
def matrix : Matrix Rat 4 2 := fun j =>
  match j.val with
  | 0 => two (-1) 1
  | 1 => two 1 (-2)
  | 2 => two 1 1
  | _ => two (-1) (-1)

def rhs : Vec Rat 4 := fun i =>
  if i.val < 2 then 0 else if i.val = 2 then 6 else -6

end

def rangeProof : Extremes Rat 4 2 where
  lo := two 3 3
  hi := two 4 2
  lowerPrice i := if i.val = 0 ∨ i.val = 3 then 1/2 else 0
  upperPrice i := if i.val = 1 then 1/3 else if i.val = 2 then 2/3 else 0

theorem interval :
    ∀ x, feasible matrix rhs x → 3 ≤ dot (two 1 0) x ∧ dot (two 1 0) x ≤ 4 := by
  have low : dot (two 1 0) rangeProof.lo = 3 := by decide +kernel
  have high : dot (two 1 0) rangeProof.hi = 4 := by decide +kernel
  have ok : supports matrix rhs (two 1 0) rangeProof = true := by decide +kernel
  simpa only [low,high] using (sharp rangeProof ok).2.2

theorem integerStates (a b : Nat) (totalSix : a + b = 6) :
    Survey.Compatible a b ↔ (a = 3 ∧ b = 3) ∨ (a = 4 ∧ b = 2) := by
  rw [Survey.identifiedSet]
  omega

theorem discrete (a b : Nat) (t : a + b = 6) (h : Survey.Compatible a b) :
    feasible matrix rhs (two a b) ∧ 3 ≤ dot (two 1 0) (two a b) ∧
      dot (two 1 0) (two a b) ≤ 4 := by
  have ok : feasible matrix rhs (two a b) := by
    rcases (integerStates a b t).mp h with ⟨rfl,rfl⟩ | ⟨rfl,rfl⟩ <;>
      unfold feasible <;> decide +kernel
  exact ⟨ok,interval _ ok⟩

theorem strictRelaxation : feasible matrix rhs (two (7/2) (5/2)) ∧
    dot (two 1 0) (two (7/2) (5/2)) ≠ 3 ∧ dot (two 1 0) (two (7/2) (5/2)) ≠ 4 := by
  unfold feasible
  decide +kernel
end NyeStack.Calibration

namespace NyeStack.Sensing.Game
variable {X : Type} {m k : Nat} (G : Game X m k)

def permits (x : X) (u : Fin (k+1)) := (G.moves x u).all G.safe

/-- The earlier one-step menu theorem checks successors. Our horizon
    includes the current state, so its safety remains a separate premise. -/
theorem oneStep (xs : List X) :
    G.possible 1 xs = true ↔ (∀ x ∈ xs, G.safe x = true) ∧
      Regulation.check xs (List.finRange m) (List.finRange (k+1)) G.observe G.permits = true := by
  rw [G.splitInfo 0,Regulation.commonAction]
  simp only [possible,permits,List.all_eq_true,List.mem_finRange,true_implies,true_and]
  constructor
  · rintro ⟨safe,next⟩
    refine ⟨safe,fun o => ?_⟩
    obtain ⟨a,h⟩ := next o
    exact ⟨a,fun x hx see y hy => h y ((G.exactly _ _ _ _).mpr ⟨x,hx,see,hy⟩)⟩
  · rintro ⟨safe,next⟩
    refine ⟨safe,fun o => ?_⟩
    obtain ⟨a,h⟩ := next o
    refine ⟨a,fun y hy => ?_⟩
    obtain ⟨x,hx,see,moves⟩ := (G.exactly _ _ _ _).mp hy
    exact h x hx see y moves
end NyeStack.Sensing.Game
