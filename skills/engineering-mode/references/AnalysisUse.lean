import OuterCorner
import UniformRate
import TentEnergy

/-!
Binary decay leaves one tick on the diagonal with a changing
denominator. Constant factors cannot repair four missing powers.
Shrinking support can conceal energy from the squared mass.
-/
namespace NyeStack.AnalysisUse
set_option genInjectivity false
open UniformRate OuterCorner

def binary : Nat → Nat → Nat
  | 0,_ => 1
  | n+1,0 => 2^(n+1)
  | n+1,i+1 => binary n i

theorem last (n : Nat) :
    block (n+1) (n+1) (pos (binary n)) = block (n+1) (n+1) (neg (binary n)) + 1 ∧
    block (n+1) (n+2) (pos (binary n)) = block (n+1) (n+2) (neg (binary n)) := by
  have t := shapes (binary n) n
  have a : binary n n = 1 := by
    clear t
    induction n with
    | zero => rfl
    | succ n ih => exact ih
  rw [a] at t
  exact t

theorem sameGap :
    ¬Bound fast (fun i => 2*norm i) den ∧ Bound slow (fun i => 2*norm i) den := by
  have use (u : Nat → Nat) := comparable u (fun i => 2*norm i) norm den 2 positive
    (fun _ => Nat.pow_pos (Nat.zero_lt_succ _))
    (fun _ => Nat.le_mul_of_pos_left _ (by decide : 0 < 2))
    (fun _ => Nat.le_refl _)
  exact ⟨fun h => divergence ((use fast).mpr h),(use slow).mp gap.2.2⟩

theorem energyLoss :
    TentEnergy.TendsToZero (fun m => TentEnergy.mass (m*m) m) ∧
    ¬TentEnergy.TendsToZero (fun m => TentEnergy.energy (m*m) m) :=
  ⟨TentEnergy.lightMass,TentEnergy.critical.2.2⟩

end NyeStack.AnalysisUse
