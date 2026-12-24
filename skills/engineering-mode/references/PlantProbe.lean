/-! Scalar linear plant d·next = a·state + b·command.
The two coefficients are nonnegative integer numerators on the same
externally fixed positive scale d. A signed measurement is given by its
positive and negative terms. No truncation or rounding is performed. -/
namespace NyeStack.PlantProbe
set_option genInjectivity false

structure Plant where
  a : Nat
  b : Nat

abbrev Pair := Nat × Nat
def fits (p : Plant) (x u y : Pair) (d : Nat) :=
  p.a*x.1 + p.b*u.1 + d*y.2 = p.a*x.2 + p.b*u.2 + d*y.1

/-- Reference readings in units of 1/d. The first command is minus
the state. The other moves the actuator while the state is zero. -/
def feedback (p : Plant) (g : Nat) := p.a = p.b + g
def probe (p : Plant) (b : Nat) := p.b = b
def identify (g b : Nat) : Plant := ⟨b+g,b⟩

theorem samples (p : Plant) (d g b : Nat) (pos : 0 < d) :
    (fits p (d,0) (0,d) (g,0) d ∧ fits p (0,0) (d,0) (b,0) d) ↔
    feedback p g ∧ probe p b := by
  unfold fits feedback probe
  change (p.a*d = 0+p.b*d+d*g ∧ 0+p.b*d = 0+d*b) ↔ _
  rw [Nat.zero_add,Nat.zero_add,Nat.mul_comm p.a,Nat.mul_comm p.b,← Nat.mul_add]
  have cancel : ∀ x y, d*x=d*y → x=y :=
    fun _ _ h => Nat.le_antisymm (Nat.le_of_mul_le_mul_left (Nat.le_of_eq h) pos)
      (Nat.le_of_mul_le_mul_left (Nat.le_of_eq h.symm) pos)
  exact ⟨fun h => ⟨cancel _ _ h.1,cancel _ _ h.2⟩,
    fun h => ⟨congrArg (fun x => d*x) h.1,congrArg (fun x => d*x) h.2⟩⟩

theorem unique (p : Plant) (g b : Nat) : feedback p g ∧ probe p b ↔ p = identify g b := by
  cases p with
  | mk a c =>
    constructor
    · rintro ⟨(e : a=c+g),(f : c=b)⟩
      rw [e,f]
      rfl
    · intro e
      have a1 : a = b+g := congrArg Plant.a e
      have b1 : c = b := congrArg Plant.b e
      rw [a1,b1]
      exact ⟨rfl,rfl⟩

theorem determine (p : Plant) (d g b : Nat) (pos : 0 < d) :
    (fits p (d,0) (0,d) (g,0) d ∧ fits p (0,0) (d,0) (b,0) d) ↔ p = identify g b :=
  (samples p d g b pos).trans (unique p g b)

/-- The controlled observation does determine the closed response even
while both plant parameters remain ambiguous. -/
theorem response (p : Plant) (g x : Nat) (ok : feedback p g) :
    p.a*x = p.b*x + g*x := by
  rw [ok,Nat.mul_comm,Nat.mul_add,Nat.mul_comm x p.b,Nat.mul_comm x g]

theorem rivals (g b : Nat) :
    feedback (identify g b) g ∧ feedback (identify g (b+1)) g ∧
    ¬probe (identify g (b+1)) b :=
  ⟨rfl,rfl,fun h => Nat.not_succ_le_self b (Nat.le_of_eq h)⟩

theorem calibrated :
    fits ⟨3,2⟩ (2,0) (0,2) (1,0) 2 ∧ fits ⟨3,2⟩ (0,0) (2,0) (2,0) 2 :=
  (determine _ 2 1 2 (by decide)).mpr rfl

theorem falseFit :
    fits ⟨2,1⟩ (2,0) (0,2) (1,0) 2 ∧ ¬fits ⟨2,1⟩ (0,0) (2,0) (2,0) 2 :=
  ⟨rfl,fun h => (show 2 ≠ 4 by decide) h⟩

end NyeStack.PlantProbe
