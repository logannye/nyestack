import Capability
import EngineTrace

/-! A checked answer can be used at the original capability boundary.
    The caller supplies the theory, authoritative cut and current grant. -/
namespace NyeStack.ReadCapability
open EngineRead

variable (grant : Bool) (dead : List Nat) (rows : List Row)

/-- A continuation receives a selection together with proof of the stated obligation
    and the exact reader conditions. It cannot discard those conditions. -/
def obligation (target : Selection → Prop) : Spec where
  Input := Selection
  pre := fun _ => True
  Out := fun _ => Selection
  post := fun want seen => Eligible want seen grant dead rows ∧ target want

variable (meaning : Nat → Prop)

def query := obligation grant dead rows (fun x => Statement meaning x.row)

/-- A search can abstain. Submitting a candidate requires a witness in its actual
    interpretation before the checker considers support and eligibility. -/
def checker : (query grant dead rows meaning).Checker where
  Witness := fun _ seen => PLift (Statement meaning seen.row)
  test := fun want seen _ => read want seen grant dead rows
  sound := fun _ _ term _ ok => attach meaning ok term.down

theorem accepted (x : (query grant dead rows meaning).Request)
    (y : Selection) (h : Statement meaning y.row) :
    ((checker grant dead rows meaning).submit x y ⟨h⟩).isSome = true ↔
      Eligible x.val y grant dead rows :=
  (Spec.Checker.exact (checker grant dead rows meaning) x y ⟨h⟩).trans
    (read_iff x.val y grant dead rows)

/-- Transfer only by an explicit implication at each requested endpoint. -/
def transfer (target : Selection → Prop)
    (use : ∀ x, Statement meaning x.row → target x) :
    Spec.Reduction (query grant dead rows meaning) (obligation grant dead rows target) where
  ask := fun x => x
  recover := fun x answer => ⟨answer.val, consume answer.property (use x.val)⟩

section Example

def cut : Scope := ⟨1,2,3,4,5,6,7,8,9⟩
def original : Row := ⟨0,0,1,true,[]⟩
def alternative : Row := ⟨1,1,1,true,[]⟩
def useOld : Selection := ⟨cut,⟨2,2,2,true,[0,1,0]⟩⟩
def useNew : Selection := ⟨cut,⟨3,2,2,true,[1,1,1]⟩⟩
def book := [useNew.row, useOld.row, alternative, original]
def theory (n : Nat) : Prop := if n = 2 then ∀ x : Nat, x + 0 + 0 + 0 = x else ∀ x : Nat, x + 0 = x

theorem fresh : Statement theory useNew.row := fun _ => rfl

theorem corrected :
    read useOld useOld true [] book = true ∧
    read useOld useOld true [0] book = false ∧
    read useNew useNew true [0] book = true ∧
    read useOld useNew true [0] book = false ∧
    read useNew useNew false [0] book = false := by decide

theorem changed :
    read useOld {useOld with row.premises := [0,0,1]} true [] book = false ∧
    read useOld {useOld with row.affirmative := false} true [] book = false ∧
    read useOld {useOld with scope.head := 5} true [] book = false ∧
    read useOld {useOld with scope.acquisition := 6} true [] book = false ∧
    read useOld {useOld with scope.epoch := 10} true [] book = false ∧
    read useNew useNew true [] (original :: book) = false := by decide

/-- Specialize a checked universal statement while retaining support after correction. -/
theorem specialize (n : Nat) :
    Eligible useNew useNew true [0] book ∧ n + 0 + 0 + 0 = n :=
  consume (attach (want := useNew) (seen := useNew) (grant := true)
    (dead := [0]) (rs := book) theory corrected.2.2.1 fresh) (fun h => h n)

theorem submitted :
    ((checker true [0] book theory).submit ⟨useNew, trivial⟩ useNew ⟨fresh⟩).isSome = true :=
  (accepted true [0] book theory ⟨useNew, trivial⟩ useNew fresh).mpr (specialize 7).1

def profile : Profile := ⟨fun i => if i < 2 then 1 else 2, fun i => if i < 2 then 3 else 4⟩
def initial : List Edit := [.issue useOld.row, .issue alternative, .issue original]
def correctedLog : List Edit := .withdraw original :: initial

theorem journal :
    History profile (.restore useOld.row useNew.row :: correctedLog) ⟨[0], book⟩ :=
  (replay_iff _ _ _).mp (by decide)

theorem invalidHistory :
    replay profile [.issue useOld.row] = none ∧
    replay profile (.restore useOld.row useNew.row :: initial) = none ∧
    replay profile (.restore useOld.row useNew.row :: .withdraw alternative :: correctedLog) = none ∧
    replay profile (.issue original :: correctedLog) = none ∧
    replay profile (.restore useOld.row {useNew.row with premises := [1]} :: correctedLog) = none ∧
    replay {profile with resultType := fun i => if i < 2 then i else 2}
      (.restore useOld.row useNew.row :: correctedLog) = none := by decide

end Example
end NyeStack.ReadCapability
