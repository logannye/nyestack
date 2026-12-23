import LawPorts
import Resolution
import PrefixCover

/-! Two provider families for one fixed question. Their proofs live in
    separate modules. This consumer imports both and names the common link
    back to the original graph problem. -/
namespace NyeStack.TriangleRules
open Assurance CNF Triangle

inductive Provider where
  | resolution | enumeration
  deriving DecidableEq

def test : Provider → Prop
  | .resolution => Resolution.replay formula Resolution.five = true
  | .enumeration => Cube.check Cube.Trial.evaluate [] 3 Cube.Trial.shards = true

theorem ready (p : Provider) : test p := by
  cases p with
  | resolution => exact Resolution.accepted
  | enumeration => exact Cube.Trial.accepted

theorem throughCount (n : Nat) (r : Cube.Report)
    (check : Cube.check Cube.Trial.evaluate [] 3 r = true) (recount : r.total = n)
    (zero : n = 0) : Unsat formula := by
  have amount := (Cube.exactlyOnce check).2.2.symm.trans (recount.trans zero)
  intro v sat
  exact List.countP_eq_zero.mp amount _ ((Cube.member [v 1,v 2,v 3] 3).mpr rfl)
    ((Cube.Trial.projection v).trans ((test_iff v formula).mpr sat))

theorem establish (p : Provider) : test p → Unsat formula := by
  cases p with
  | resolution => exact fun ok => Resolution.sound (steps := Resolution.five) ok
  | enumeration => exact fun ok => throughCount 0 Cube.Trial.shards ok rfl rfl

def goal := ∀ x, ¬ legal x

theorem transfer : Unsat formula → goal :=
  exclude legal encode (fun x => (exactEncoding x).mpr)

inductive Id where
  | certificate (p : Provider)
  | verify (p : Provider)
  | lift
  deriving DecidableEq

def library : Id → Law
  | .certificate p => fact (ready p)
  | .verify p => implication (establish p)
  | .lift => implication transfer

def composite (p : Provider) : Law :=
  (library .lift).plug (fun _ => library (.verify p)) (fun _ => rfl)

theorem consumer (p : Provider) : goal :=
  afterPlug (composite p) (fun _ => library (.certificate p))
    (fun _ => rfl) (fun _ i => Empty.elim i)

theorem checkerControl :
    ¬ ∀ i, (validation Resolution.checker formula () (Resolution.five.take 4)).need i :=
  fun all => by
    have bad := ((needs _ _ _ _).mp all).2
    exact Bool.noConfusion (Resolution.wrongInput.2.1.symm.trans bad)

theorem scope : ¬ Unsat relaxed :=
  fun h => h _ weakened

end NyeStack.TriangleRules
