/-!
Residual and forward errors are in declared integer ticks. Multiplying
all coordinates by a common denominator handles a nonnegative rational
grid. There is no implicit rounding, condition estimate or existence claim.
-/
namespace NyeStack.Residual
set_option genInjectivity false

theorem cancel {a b : Nat} (c : Nat) (h : c + a ≤ c + b) : a ≤ b :=
  Nat.le_of_not_lt (fun lt => Nat.not_lt_of_le h (Nat.add_lt_add_left lt c))

/-- A bound on the preconditioned defect plus a bound on the
    preconditioned residual. All norms and their scales are explicit. -/
structure Estimate (X Y : Type) (A : X → Y) where
  domain : X → Prop
  error : X → X → Nat
  residual : Y → Y → Nat
  lifted : Y → Y → Nat
  loss : Nat
  gap : Nat
  gain : Nat
  positive : 0 < gap
  defect : ∀ x y, domain x → domain y →
    (loss + gap) * error x y ≤ loss * error x y + lifted (A x) (A y)
  bounded : ∀ u v, lifted u v ≤ gain * residual u v

variable {X Y : Type} {A : X → Y}

theorem forward (c : Estimate X Y A) (x y : X) (a : c.domain x) (b : c.domain y)
    (r : Nat) (h : c.residual (A x) (A y) ≤ r) :
    c.gap * c.error x y ≤ c.gain * r := by
  have z := c.defect x y a b
  rw [Nat.mul_comm (c.loss + c.gap),Nat.mul_add,
    Nat.mul_comm _ c.loss,Nat.mul_comm _ c.gap] at z
  exact Nat.le_trans (cancel _ z) (Nat.le_trans (c.bounded _ _) (Nat.mul_le_mul_left c.gain h))

theorem certify (c : Estimate X Y A) (x y : X) (a : c.domain x) (b : c.domain y)
    (r cap : Nat) (h : c.residual (A x) (A y) ≤ r) (enough : c.gain * r ≤ c.gap * cap) :
    c.error x y ≤ cap :=
  Nat.le_of_not_lt (fun large => Nat.not_lt_of_le
    (Nat.le_trans (forward c x y a b r h) enough) (Nat.mul_lt_mul_of_pos_left large c.positive))

def Near (r x y : Nat) := x ≤ y + r ∧ y ≤ x + r

theorem triangle {r s x y z : Nat} (a : Near r x y) (b : Near s y z) : Near (r+s) x z := by
  constructor
  · have h := Nat.le_trans a.1 (Nat.add_le_add_right b.1 r)
    rw [Nat.add_assoc,Nat.add_comm s r] at h
    exact h
  · have h := Nat.le_trans b.2 (Nat.add_le_add_right a.2 s)
    rw [Nat.add_assoc] at h
    exact h

theorem row {x y p q r s : Nat} (sum : p + x ≤ q + y + r) (part : q ≤ p + s) :
    x ≤ y + (r+s) := by
  have h := Nat.le_trans sum (Nat.add_le_add_right (Nat.add_le_add_right part y) r)
  rw [Nat.add_assoc p s,Nat.add_assoc p,Nat.add_comm s y,Nat.add_assoc y,Nat.add_comm s r] at h
  exact cancel _ h

theorem difference {x y p q r s : Nat} (sum : Near r (p+x) (q+y)) (part : Near s p q) :
    Near (r+s) x y :=
  ⟨row sum.1 part.2,row sum.2 part.1⟩

abbrev Vec := Nat × Nat
def close (r : Nat) (x y : Vec) := Near r x.1 y.1 ∧ Near r x.2 y.2
def matrix (x : Vec) : Vec := (x.1 + x.2, (x.1 + x.2) + x.2)

/-- The exact matrix has rows (1,1) and (1,2). Eliminate the first
    coordinate, then the second. The infinity error factor is sharp. -/
theorem coupled (x y : Vec) (r : Nat) (a : close r (matrix x) (matrix y)) :
    Near (r+(r+r)) x.1 y.1 ∧ Near (r+r) x.2 y.2 := by
  have u : Near r (x.1 + x.2) (y.1 + y.2) := a.1
  have v : Near (r+r) x.2 y.2 := difference a.2 u
  rw [Nat.add_comm x.1,Nat.add_comm y.1] at u
  exact ⟨difference u v,v⟩

theorem noisy (x b y : Vec) (r d : Nat) (a : close r (matrix x) b) (e : close d b (matrix y)) :
    let k := r+d
    Near (k+(k+k)) x.1 y.1 ∧ Near (k+k) x.2 y.2 :=
  coupled x y (r+d) ⟨triangle a.1 e.1,triangle a.2 e.2⟩

theorem tight :
    close 1 (matrix (3,0)) (matrix (0,2)) ∧ ¬Near 2 3 0 ∧ ¬Near 1 0 2 :=
  ⟨⟨⟨by decide,by decide⟩,⟨by decide,by decide⟩⟩,fun h => (show ¬ 3 ≤ 0+2 by decide) h.1,
    fun h => (show ¬ 2 ≤ 0+1 by decide) h.2⟩

def singular (x : Vec) : Vec := (x.1+x.2,x.1+x.2)

theorem kernel :
    singular (1,0) = singular (0,1) ∧ ¬close 0 (1,0) (0,1) :=
  ⟨rfl,fun h => (show ¬(1 : Nat) ≤ 0 by decide) h.1.1⟩

end NyeStack.Residual
