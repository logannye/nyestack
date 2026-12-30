/-!
A complete invariant ball described by successively finer relations.
A step gains one level. Joining two estimates may cost a fixed number
of levels. For ordinary metric contraction these can be geometric
error bounds, with the loss chosen so that twice the finer bound
fits inside the target. No fixed point is assumed in the premises.
-/
namespace NyeStack.Contraction
set_option genInjectivity false
variable {X : Type}

def Cauchy (near : Nat → X → X → Prop) (f : Nat → X) :=
  ∀ n, ∃ k, ∀ i j, k ≤ i → k ≤ j → near n (f i) (f j)
def Limit (near : Nat → X → X → Prop) (f : Nat → X) (x : X) :=
  ∀ n, ∃ k, ∀ i, k ≤ i → near n (f i) x

structure Ball (X : Type) where
  has : X → Prop
  near : Nat → X → X → Prop
  loss : Nat
  coarse : ∀ x y, has x → has y → near 0 x y
  lower : ∀ n x y, near (n+1) x y → near n x y
  join : ∀ n x y z, near (n+loss) x y → near (n+loss) x z → near n y z
  separate : ∀ x y, (∀ n, near n x y) → x = y
  complete : ∀ f, (∀ i, has (f i)) → Cauchy near f → ∃ x, has x ∧ Limit near f x

structure Problem (X : Type) where
  ball : Ball X
  center : X
  base : ball.has center
  step : X → X
  solves : X → Prop
  invariant : ∀ x, ball.has x → ball.has (step x)
  closer : ∀ n x y, ball.has x → ball.has y →
    ball.near n x y → ball.near (n+1) (step x) (step y)
  original : ∀ x, ball.has x → (step x = x ↔ solves x)

variable (p : Problem X)

def iter : Nat → X
  | 0 => p.center
  | n+1 => p.step (iter n)

theorem stays (n : Nat) : p.ball.has (iter p n) := by
  induction n with
  | zero => exact p.base
  | succ _ ih => exact p.invariant _ ih

theorem tail (n i j : Nat) (a : n ≤ i) (b : n ≤ j) :
    p.ball.near n (iter p i) (iter p j) := by
  induction n generalizing i j with
  | zero => exact p.ball.coarse _ _ (stays p i) (stays p j)
  | succ n ih =>
    cases i with
    | zero => exact False.elim (Nat.not_lt_zero n a)
    | succ i =>
      cases j with
      | zero => exact False.elim (Nat.not_lt_zero n b)
      | succ j =>
        exact p.closer n _ _ (stays p i) (stays p j)
          (ih i j (Nat.le_of_succ_le_succ a) (Nat.le_of_succ_le_succ b))

theorem converges : ∃ x, p.ball.has x ∧ Limit p.ball.near (iter p) x :=
  p.ball.complete (iter p) (stays p) (fun n => ⟨n,tail p n⟩)

theorem fixed (x : X) (a : p.ball.has x) (h : Limit p.ball.near (iter p) x) :
    p.step x = x := by
  apply p.ball.separate
  intro n
  obtain ⟨k,t⟩ := h (n+p.ball.loss)
  exact p.ball.join n (iter p (k+1)) _ _
    (p.ball.lower _ _ _ (p.closer _ _ _ (stays p k) a (t k (Nat.le_refl _))))
    (t (k+1) (Nat.le_succ _))

theorem alone (x y : X) (a : p.ball.has x) (b : p.ball.has y)
    (sx : p.solves x) (sy : p.solves y) : x = y := by
  apply p.ball.separate
  intro n
  induction n with
  | zero => exact p.ball.coarse _ _ a b
  | succ n ih =>
    have h := p.closer _ _ _ a b ih
    rw [(p.original x a).mpr sx,(p.original y b).mpr sy] at h
    exact h

theorem localSolution :
    ∃ x, p.ball.has x ∧ p.solves x ∧ Limit p.ball.near (iter p) x ∧
      ∀ y, p.ball.has y → p.solves y → y = x := by
  obtain ⟨x,a,h⟩ := converges p
  have s := (p.original _ a).mp (fixed p x a h)
  exact ⟨x,a,s,h,fun y b u => alone p y x b a u s⟩

/-- For radius 1/8 and a positive integer tail diagonal, the proposed
    bound 1/(delta (n+1)²) + 3/32 is compared to the radius. This is
    an arithmetic test. Instantiating the ball still requires proofs
    of the infinite tail bounds. -/
def image (n delta : Nat) :=
  let d := delta*(n+1)^2
  (32 + 3*d,32*d)
def status (n delta : Nat) :=
  if delta = 0 then 0 else if 8*(image n delta).1 ≤ (image n delta).2 then 2 else 1

/-- The projected relation x+x² = 5/16 evaluated at x = 1/4. -/
def projected := (1*4 + 1^2,5)

theorem lostMode :
    projected.1 = projected.2 ∧ status 7 1 = 2 ∧ status 3 1 = 1 ∧ status 7 0 = 0 ∧
    (∀ m : Nat, 0*m ≠ 1) := by
  refine ⟨rfl,rfl,rfl,rfl,?_⟩
  intro m
  rw [Nat.zero_mul]
  decide

end NyeStack.Contraction
