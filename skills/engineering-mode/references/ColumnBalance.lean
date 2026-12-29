import Transit
import Weighted

/-! A stock vector records counts. A transaction is a finite
    combination of debit and credit columns with explicit boundary ports. -/
namespace NyeStack.ColumnBalance
set_option genInjectivity false
variable {I R A : Type}

def add (x y : I → Nat) (i : I) := x i + y i
def scale (k : Nat) (x : I → Nat) (i : I) := k * x i

def dot (w x : I → Nat) : List I → Nat
  | [] => 0
  | i :: is => w i * x i + dot w x is

def flow (s : R → I → Nat) : List (R × Nat) → I → Nat
  | [] => fun _ => 0
  | (r,k) :: xs => add (scale k (s r)) (flow s xs)

theorem plus (w x y : I → Nat) (is : List I) :
    dot w (add x y) is = dot w x is + dot w y is := by
  induction is with
  | nil => rfl
  | cons i is ih =>
    change w i * (x i + y i) + dot w (add x y) is = (w i * x i + dot w x is) + (w i * y i + dot w y is)
    rw [ih, Nat.mul_add, Nat.add_assoc, ← Nat.add_assoc (w i * y i),
      Nat.add_comm (w i * y i) (dot w x is), Nat.add_assoc (dot w x is), Nat.add_assoc]

theorem times (k : Nat) (w x : I → Nat) (is : List I) :
    dot w (scale k x) is = k * dot w x is := by
  induction is with
  | nil => exact (Nat.mul_zero k).symm
  | cons i is ih =>
    change w i * (k * x i) + dot w (scale k x) is = k * (w i * x i + dot w x is)
    rw [ih, Nat.mul_add, ← Weighted.regroup, Nat.mul_comm (w i) k, Weighted.regroup]

theorem same (is : List I) (w x y : I → Nat) (h : ∀ i, x i = y i) :
    dot w x is = dot w y is := by
  induction is with
  | nil => rfl
  | cons i is ih =>
    change w i * x i + dot w x is = w i * y i + dot w y is
    rw [ih,h]

theorem batch (is : List I) (w : I → Nat) (p q : R → I → Nat)
    (h : ∀ r, dot w (p r) is = dot w (q r) is) (xs : List (R × Nat)) :
    dot w (flow p xs) is = dot w (flow q xs) is := by
  induction xs with
  | nil => rfl
  | cons rk xs ih =>
    obtain ⟨r,k⟩ := rk
    rw [flow, flow, plus, plus, times, times, h r, ih]

/-- The equality of the two sides of the ledger avoids truncated subtraction. -/
def Ledger (p q : R → I → Nat) (xs : List (R × Nat)) (x y input output : I → Nat) :=
  ∀ i, add (add x input) (flow p xs) i = add (add y output) (flow q xs) i

theorem boundary (is : List I) (w : I → Nat) (p q : R → I → Nat)
    (h : ∀ r, dot w (p r) is = dot w (q r) is)
    {xs : List (R × Nat)} {x y input output : I → Nat}
    (t : Ledger p q xs x y input output) :
    dot w x is + dot w input is = dot w y is + dot w output is := by
  have e := same is w _ _ t
  rw [plus,plus w (add y output),plus,plus,batch is w p q h xs] at e
  exact Transit.cancel _ _ _ e

theorem closed (is : List I) (w : A → I → Nat) (p q : R → I → Nat)
    (balanced : ∀ a r, dot (w a) (p r) is = dot (w a) (q r) is)
    {xs : List (R × Nat)} {x y : I → Nat}
    (t : Ledger p q xs x y (fun _ => 0) (fun _ => 0)) :
    ∀ a, dot (w a) x is = dot (w a) y is :=
  fun a => Transit.cancel _ _ _ (boundary is _ p q (balanced a) t)

def credit (_ : Unit) (i : Bool) : Nat := if i then 1 else 0
def debit (_ : Unit) (i : Bool) : Nat := if i then 0 else 1

/-- Two reservoirs use the same carbon unit and a single internal transfer. -/
theorem carbon (x y : Bool → Nat) (xs : List (Unit × Nat))
    (t : Ledger credit debit xs x y (fun _ => 0) (fun _ => 0)) :
    dot (fun _ => 1) x [false,true] = dot (fun _ => 1) y [false,true] :=
  closed [false,true] (fun (_ : Unit) _ => 1) credit debit (fun _ _ => rfl) t ()

theorem leak :
    let start := fun (_ : Bool) => (0 : Nat)
    Ledger credit debit [] start (credit ()) (credit ()) start ∧
    dot (fun _ => 1) start [false,true] ≠ dot (fun _ => 1) (credit ()) [false,true] :=
  ⟨fun i => by cases i <;> rfl,by decide⟩

end NyeStack.ColumnBalance
