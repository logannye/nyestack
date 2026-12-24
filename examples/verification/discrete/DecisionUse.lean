import Definability
import Automata
import Execution
import Truncation
import Policies
import Deviations

/-! Concrete receiving questions over the discrete contracts. -/
namespace NyeStack.DecisionUse
set_option genInjectivity false

theorem reversed : ¬ ∃ f, Definability.Defines Definability.two f (fun x => x = true) :=
  Definability.obstruction _ Definability.swap _ true rfl (fun h => nomatch h)

def toggles (state bit : Bool) := if bit then !state else state

theorem reachable : Automata.Reaches toggles false (fun b => b = true) :=
  (Automata.reduction _ _ _).mp ⟨[false,true],(fun h => nomatch h),rfl⟩

open Automata.Point

theorem synchronize :
    Automata.Shortest Automata.merge [b,c] :=
  Automata.optimum _ _ (by intro x y; cases x <;> cases y <;> rfl) Automata.two

theorem emitted :
    ∃ k y, Execution.Steps Execution.tick 2 k y ∧ Execution.tick y = none ∧
      (Execution.three.emit y).1 = [true,false,true] ∧
      3 ≤ 1+k+(Execution.three.emit y).2 ∧ 1+k+(Execution.three.emit y).2 ≤ 6 :=
  Execution.transfer Execution.twice Execution.three 1 1 0 (.tick rfl (.done _)) rfl

def shard (x : Nat × Nat) := x.2
def stream := [(9,0),(8,0),(7,1),(6,0),(5,1),(4,0)]

theorem twoBest :
    Truncation.prefixOf 2 (Truncation.route shard (fun _ => 2) stream) = [(9,0),(8,0)] :=
  Truncation.preserve shard stream 2 _ (fun _ => Nat.le_refl _)

theorem informed (w : List Bool) :
    ¬Policies.Failure Bool.not (Policies.test true false) w :=
  (Policies.exactTest Bool.not (Policies.test true false)).mp rfl w

theorem blind : ∃ w, Policies.Failure id (Policies.test false false) w :=
  Policies.witness id (Policies.test false false) rfl

open Deviations

theorem deviation : ¬ ∀ d, exitGame.legal stay d = true →
    exitGame.payoff (replace exitGame.choose stay d) d.1 ≤ exitGame.payoff stay d.1 + 2 := by
  intro bound
  have h := (complete exitGame stay 2 moves covered).mpr bound
  exact absent exitGame stay 2 _ h _ (covered _ profitable.1) profitable

end NyeStack.DecisionUse
