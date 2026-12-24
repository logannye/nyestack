import Weighted
/-!
The mode is chosen afresh at each tick. Every mode must preserve the
same domain and satisfy a bound in the same positive definite energy.
The ordered form works with a supplied monotone scalar multiplication.
The integer form clears the common denominator before iterating.
-/
namespace NyeStack.Switching
set_option genInjectivity false
variable {S M X : Type}

def run (step : M → S → S) : List M → S → S
  | [],x => x
  | m::ms,x => run step ms (step m x)

structure Energy (S M X : Type) where
  inDomain : S → Prop
  origin : S
  zero : X
  value : S → X
  le : X → X → Prop
  reflexive : ∀ x, le x x
  chain : ∀ {x y z}, le x y → le y z → le x z
  definite : ∀ x, inDomain x → (le (value x) zero ↔ x = origin)
  admitted : inDomain origin
  factor : X → X
  monotone : ∀ {x y}, le x y → le (factor x) (factor y)
  fixed : factor zero = zero
  contracts : ∀ v, ¬le v zero → ¬le v (factor v)
  step : M → S → S
  invariant : ∀ m x, inDomain x → inDomain (step m x)
  loss : ∀ m x, inDomain x → le (value (step m x)) (factor (value x))

def power (f : X → X) : Nat → X → X
  | 0,v => v
  | n+1,v => power f n (f v)

variable (e : Energy S M X)

theorem preserves (n : Nat) {x y : X} (h : e.le x y) :
    e.le (power e.factor n x) (power e.factor n y) := by
  induction n generalizing x y with
  | zero => exact h
  | succ n ih => exact ih (e.monotone h)

theorem bound (ms : List M) (x : S) (h : e.inDomain x) :
    e.inDomain (run e.step ms x) ∧
    e.le (e.value (run e.step ms x)) (power e.factor ms.length (e.value x)) := by
  induction ms generalizing x with
  | nil => exact ⟨h,e.reflexive _⟩
  | cons m ms ih =>
    obtain ⟨stay,decay⟩ := ih _ (e.invariant m x h)
    exact ⟨stay,e.chain decay (preserves e ms.length (e.loss m x h))⟩

theorem stays (ms : List M) : run e.step ms e.origin = e.origin := by
  obtain ⟨h,k⟩ := bound e ms e.origin e.admitted
  have z := (e.definite _ e.admitted).mpr rfl
  have fix (n : Nat) : power e.factor n e.zero = e.zero := by
    induction n with
    | zero => rfl
    | succ n ih => rw [power,e.fixed,ih]
  apply (e.definite _ h).mp
  have t := e.chain k (preserves e ms.length z)
  rw [fix] at t
  exact t

theorem strict (m : M) (x : S) (h : e.inDomain x) (ne : x ≠ e.origin) :
    ¬e.le (e.value x) (e.value (e.step m x)) :=
  fun up => e.contracts _ (fun z => ne ((e.definite _ h).mp z)) (e.chain up (e.loss m x h))

theorem scaled (step : M → S → S) (v : S → Nat) (d g : Nat)
    (law : ∀ m x, d*v (step m x) ≤ g*v x) (ms : List M) (x : S) :
    d^ms.length * v (run step ms x) ≤ g^ms.length * v x := by
  induction ms generalizing x with
  | nil => exact Nat.le_refl _
  | cons m ms ih =>
    change d^(ms.length+1) * v (run step ms (step m x)) ≤ g^(ms.length+1) * v x
    rw [Nat.pow_succ,Nat.pow_succ,Nat.mul_comm (d^ms.length),
      Weighted.regroup,Weighted.regroup (g^ms.length)]
    have t := Nat.mul_le_mul_left d (ih (step m x))
    rw [← Weighted.regroup d (g^ms.length),Nat.mul_comm d (g^ms.length),Weighted.regroup (g^ms.length)] at t
    exact Nat.le_trans t (Nat.mul_le_mul_left _ (law m x))

abbrev Point := Nat × Nat
def a (x : Point) : Point := (2*x.2,0)
def b (x : Point) : Point := (0,2*x.1)
def choose (m : Bool) := if m then a else b
def ea (x : Point) := x.1 + 4*x.2
def eb (x : Point) := x.2 + 4*x.1

theorem alone (x : Point) : 2*ea (a x) ≤ ea x ∧ 2*eb (b x) ≤ eb x := by
  change 2*(2*x.2+0) ≤ x.1+4*x.2 ∧ 2*(2*x.1+0) ≤ x.2+4*x.1
  rw [Nat.add_zero,Nat.add_zero,← Weighted.regroup,← Weighted.regroup 2 2 x.1]
  exact ⟨Nat.le_add_left _ _,Nat.le_add_left _ _⟩

theorem alsoAlone (ms : List Unit) (x : Point) :
    2^ms.length * ea (run (fun _ => a) ms x) ≤ 1^ms.length * ea x := by
  apply scaled
  intro _ y
  rw [Nat.mul_comm 1,Nat.mul_one]
  exact (alone y).1

theorem incompatible (x : Point) :
    a (a x) = (0,0) ∧ b (b x) = (0,0) ∧
    run choose [true,false] (0,1) = (0,4) ∧
    ¬ 2*ea (b (1,0)) ≤ ea (1,0) ∧ ¬ 2*eb (a (0,1)) ≤ eb (0,1) :=
  ⟨rfl,rfl,rfl,by decide,by decide⟩

end NyeStack.Switching
