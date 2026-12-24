import RareLabel

/-!
Least uniform bound over rational input laws and randomized learners
with finite coins. A bound a/b is compared by cross multiplication.
The strict event can have zero probability at the threshold while its
supremum over input laws approaches a positive fraction.
-/
namespace NyeStack.SharpRisk
set_option genInjectivity false
open Weighted RareLabel

theorem cross (a b c d : Nat) : a*b*(c*d) = a*c*(b*d) := by
  rw [regroup,← regroup b,Nat.mul_comm b c,regroup c,regroup]

theorem power (a b n : Nat) : (a*b)^n = a^n*b^n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [Nat.pow_succ,ih,Nat.pow_succ,Nat.pow_succ]
    exact cross _ _ _ _

theorem swap (a b c : Nat) : a*b*c = a*c*b := by
  rw [regroup,Nat.mul_comm b c,regroup]

theorem distribute (a b c : Nat) : (a+b)*c = a*c + b*c := (Draws.spread _ _ _).symm

theorem expansion (y n k : Nat) (h : k ≤ y+1) :
    (y+1)^n * k ≤ y^n * k + n * (y+1)^n := by
  induction n with
  | zero =>
    rw [Nat.zero_mul]
    exact Nat.le_refl _
  | succ n ih =>
    have t := Nat.mul_le_mul_right (y+1) ih
    rw [swap _ k,distribute,swap _ k,regroup n,← Nat.pow_succ] at t
    apply Nat.le_trans t
    rw [Nat.mul_succ (y^n),distribute,Nat.pow_succ y,distribute n,
      Nat.one_mul,Nat.add_assoc,Nat.add_comm (y^n*k)]
    exact Nat.add_le_add_left (Nat.add_le_add_left
      (Nat.mul_le_mul (Nat.pow_le_pow_left (Nat.le_succ y) n) h) _) _

theorem strips {a b k : Nat} (h : a*k < b*k) : a < b :=
  Nat.lt_of_not_ge (fun c => Nat.not_lt_of_le (Nat.mul_le_mul_right k c) h)

theorem approach (a b d u n : Nat) (hd : 0 < d) (h : a*d^n < b*u^n) :
    ∃ k, 0 < k ∧ a * (d*k+1)^n < b * (u*k)^n := by
  let k := a*n*(d+1)^n + 1
  have hk : 0 < k := Nat.zero_lt_succ _
  have ky : k ≤ d*k := Nat.le_mul_of_pos_left _ hd
  have grow : (d*k+1)^n ≤ (d+1)^n * k^n := by
    rw [← power,distribute,Nat.one_mul]
    exact Nat.pow_le_pow_left (Nat.add_le_add_left hk _) _
  have spill : a*n*(d*k+1)^n < k * k^n := by
    apply Nat.lt_of_le_of_lt (Nat.mul_le_mul_left _ grow)
    rw [← regroup]
    exact Nat.mul_lt_mul_of_pos_right (Nat.lt_succ_self _) (Nat.pow_pos hk)
  have t := Nat.mul_le_mul_left a (expansion (d*k) n k (Nat.le.step ky))
  rw [← regroup,Nat.mul_add a,← regroup a,← regroup a n,power,← regroup a,swap (a*d^n)] at t
  have step := Nat.lt_of_le_of_lt t (Nat.add_lt_add_left spill _)
  have next : a*d^n*k + k = (a*d^n + 1)*k := by rw [distribute,Nat.one_mul]
  rw [← distribute,next] at step
  refine ⟨k,hk,strips (k:=k) ?_⟩
  rw [power,← regroup b,swap (b*u^n) _ k]
  exact Nat.lt_of_lt_of_le step (Nat.mul_le_mul_right _ (Nat.mul_le_mul_right k h))

theorem above (e u k : Nat) (hu : 0 < u) :
    e * (u*k + (e*k+1)) < (e+u)*(e*k+1) := by
  rw [← Nat.add_assoc,← distribute,Nat.add_comm u e,Nat.mul_succ,Nat.mul_succ,
    ← regroup,← regroup,Nat.mul_comm e (e+u)]
  exact Nat.add_lt_add_left (Nat.add_lt_add_left hu e) _

theorem below (x y e u : Nat) (h : e*(x+y) < (e+u)*y) :
    (e+u)*x ≤ u*(x+y) := by
  have t := Nat.add_lt_add_left h ((e+u)*x)
  rw [← Nat.mul_add,distribute e u (x+y),Nat.add_comm _ (e*(x+y))] at t
  exact Nat.le_of_lt (Nat.lt_of_add_lt_add_left t)

def Uniform (L : Learner) (e u n a b : Nat) :=
  ∀ x y, 0 < x+y → ∀ bit,
    b * failure L x y e u n bit ≤ a * (x+y)^n * L.denominator

theorem upper (e u n : Nat) : Uniform strategy e u n (u^n) (2*(e+u)^n) := by
  intro x y _ bit
  rw [achieve]
  unfold loss
  split
  · rename_i h
    have t := Nat.pow_le_pow_left (below _ _ _ _ h) n
    rw [power,power] at t
    change _ ≤ _ * 2
    rw [Nat.mul_one,regroup,Nat.mul_comm _ 2]
    exact Nat.mul_le_mul_left 2 t
  · rw [Nat.mul_zero,Nat.mul_zero]
    exact Nat.zero_le _

theorem lower (L : Learner) (e u n a b : Nat) (hu : 0 < u)
    (h : a*(2*(e+u)^n) < b*u^n) : ¬Uniform L e u n a b := by
  rw [← regroup] at h
  obtain ⟨k,_,lt⟩ := approach _ _ _ _ _ (Nat.lt_of_le_of_lt (Nat.zero_le e)
    (Nat.add_lt_add_left hu e)) h
  obtain ⟨bit,lb⟩ := converse L _ _ _ _ n (above e u k hu)
  intro unif
  have ub := unif (u*k) (e*k+1) (Nat.zero_lt_succ _) bit
  have t := Nat.mul_le_mul_left b lb
  rw [← regroup,← regroup b,Nat.mul_comm b 2,regroup 2] at t
  have both := Nat.le_trans t (Nat.mul_le_mul_left 2 ub)
  rw [← Nat.add_assoc,← distribute,Nat.add_comm u e,← regroup,← regroup,
    Nat.mul_comm 2 a] at both
  exact Nat.not_lt_of_le both (Nat.mul_lt_mul_of_pos_right lt L.nonzero)

theorem minimax (e u n : Nat) (_he : 0 < e) (hu : 0 < u) :
    Uniform strategy e u n (u^n) (2*(e+u)^n) ∧
    ∀ L a b, 0 < b → a*(2*(e+u)^n) < b*u^n → ¬Uniform L e u n a b :=
  ⟨upper _ _ _,fun L a b _ h => lower L e u n a b hu h⟩

theorem five :
    Uniform strategy 1 3 5 (3^5) (2*4^5) ∧ 8*3^5 ≤ 2*4^5 ∧
    (∀ L n, n < 5 → ¬Uniform L 1 3 n 1 8) := by
  refine ⟨upper _ _ _,by decide,?_⟩
  intro L n hn
  apply lower L 1 3 n 1 8 (by decide)
  cases n with
  | zero => decide
  | succ n =>
    cases n with
    | zero => decide
    | succ n =>
      cases n with
      | zero => decide
      | succ n =>
        cases n with
        | zero => decide
        | succ n =>
          cases n with
          | zero => decide
          | succ n =>
            exact False.elim (Nat.not_lt_of_le
              (Nat.succ_le_succ (Nat.succ_le_succ (Nat.succ_le_succ
                (Nat.succ_le_succ (Nat.succ_le_succ (Nat.zero_le n)))))) hn)

end NyeStack.SharpRisk
