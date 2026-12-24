import Rulebook

/-! Consequences for a migration that visits a public caller via a re-export. -/
namespace NyeStack.ChangeUse
set_option genInjectivity false
open Rulebook

theorem restart (todo : List (Bool × Nat)) :
    sweep mark ([(true,1),(true,4)] ++ todo) =
      sweep mark ([(false,0),(true,4)] ++ todo) :=
  resume mark once [(false,0),(true,4)] todo

theorem indirectCaller :
    ∃ route, Path [0] [(0,1),(1,3),(1,2)] route 3 :=
  (reachability [0] [(0,1),(1,3),(1,2)] [(0,1),(1,3),(1,2)] rfl 3).mp rfl

def input : List Handler := [.typed (3,1),.bare (7,5),.typed (9,1),.bare (11,1)]

theorem repairAt :
    (7,5) ∈ violations input ∧ (11,1) ∈ violations input ∧
    violations input = [(7,5),(11,1)] :=
  ⟨(located _ _).mpr (.tail _ (.head _)),
    (located _ _).mpr (.tail _ (.tail _ (.tail _ (.head _)))),rfl⟩

theorem prior (s : Phase) (n : Nat) (accepted : receive s n = some .reversing) :
    s = .captured ∧ n = 2 :=
  (settlement s n .reversing accepted).2 rfl

theorem exactFailure (a : Nat) (outcome : Outcome)
    (credit : killed 5 .pass .pass outcome = true) (whereAt : outcome = .failed a) :
    a = 5 := by
  have e := whereAt.symm.trans ((detection _ _ _ _).mp credit).2.2
  cases e
  rfl

end NyeStack.ChangeUse
