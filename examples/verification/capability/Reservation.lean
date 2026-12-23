import Capability
import Batch

/-! Model of the decoded reservation operation. Parsing JSON, SQLite transactions
    and replay of operation identifiers are outside these theorems. -/
namespace NyeStack.Reservation

structure Order where
  free : Nat
  amounts : List Nat

def Admissible (o : Order) : Prop :=
  o.free < 2^64 ∧ o.amounts.length ≤ 4096 ∧ ∀ x ∈ o.amounts, x < 2^64

def decision : Spec where
  Input := Order
  pre := Admissible
  Out _ := Option Nat
  post o r := ∀ left, r = some left ↔
    o.amounts.sum ≤ o.free ∧ left + o.amounts.sum = o.free

def decideBatch : decision.Method := fun o =>
  ⟨Batch.run o.val.free o.val.amounts,Batch.exact o.val.amounts o.val.free⟩

def matchesBalance (o : Order) (r : Option Nat) : Bool := decide (Batch.run o.free o.amounts = r)

def check : decision.Checker where
  Witness _ _ := Unit
  test o r _ := matchesBalance o r
  sound o r _ _ ok := by
    have eq := of_decide_eq_true (p := Batch.run o.free o.amounts = (show Option Nat from r)) ok
    rw [← eq]
    exact Batch.exact _ _

theorem unique (o : decision.Request) (r : decision.Answer o) :
    r.val = (decideBatch o).val := by
  have same : ∀ left, r.val = some left ↔ (decideBatch o).val = some left :=
    fun left => (r.property left).trans ((decideBatch o).property left).symm
  generalize r.val = a at *
  generalize (decideBatch o).val = b at *
  cases a with
  | some n => exact ((same n).mp rfl).symm
  | none =>
    cases b with
    | none => rfl
    | some n => exact (same n).mpr rfl

theorem fits (o : decision.Request) {n}
    (h : (decideBatch o).val = some n) : n < 2^64 ∧ o.val.amounts.sum < 2^64 :=
  Batch.bounded _ _ _ o.property.1 h

/-- Commit is conditional on the same epoch *and* balance at one atomic step.
    The state excludes logging and rejected-operation receipts. -/
structure State where
  epoch : Nat
  free : Nat

def commit (s : State) (expected : Nat) (o : decision.Request) (r : decision.Answer o) :
    Option State :=
  if s.epoch = expected ∧ s.free = o.val.free ∧ expected + 1 < 2^63 then
    r.val.map (fun n => ⟨expected + 1,n⟩)
  else none

theorem once {s next : State} {e : Nat} (o p : decision.Request)
    (r : decision.Answer o) (t : decision.Answer p)
    (h : commit s e o r = some next) :
    next.free + o.val.amounts.sum = s.free ∧ commit next e p t = none := by
  unfold commit at h
  split at h
  · rename_i ok
    obtain ⟨n,a,b⟩ := Option.map_eq_some_iff.mp h
    cases b
    exact ⟨((r.property n).mp a).2.trans ok.2.1.symm,by simp [commit]⟩
  · cases h

theorem exactExhaustion : Batch.run 6 [3,0,3] = some 0 := by decide
theorem orderMatters : reserve 2 3 = none ∧ reserve 3 2 = some 1 := by decide
theorem noWrap : Batch.run (2^64-1) [2^64-1,1] = none := by decide

end NyeStack.Reservation
