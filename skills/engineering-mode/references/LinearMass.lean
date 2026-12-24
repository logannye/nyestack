import Weighted

/-!
Column convention, finite dimension, pointwise equalities. The scalar
interface is used by the transposition rule and the basis argument.
It includes additive and multiplicative identities but needs no inverses.
-/
namespace NyeStack.LinearMass
set_option genInjectivity false

structure Scalar (X : Type) where
  zero : X
  one : X
  add : X → X → X
  mul : X → X → X
  empty : ∀ x, add zero x = x
  commute : ∀ x y, add x y = add y x
  assoc : ∀ x y z, add (add x y) z = add x (add y z)
  times : ∀ x y, mul x y = mul y x
  unit : ∀ x, mul x one = x
  absorb : ∀ x, mul x zero = zero
  group : ∀ x y z, mul (mul x y) z = mul x (mul y z)
  expand : ∀ x y z, mul x (add y z) = add (mul x y) (mul x z)

variable {X : Type} (s : Scalar X)
abbrev Vec (X : Type) := Nat → X
abbrev Matrix (X : Type) := Nat → Nat → X

def total : Nat → Vec X → X
  | 0,_ => s.zero
  | n+1,f => s.add (total n f) (f n)

theorem agree (n : Nat) (f g : Vec X) (h : ∀ i, i < n → f i = g i) :
    total s n f = total s n g := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [total,total,ih (fun i lt => h i (Nat.le.step lt)),h n (Nat.le_refl _)]

theorem zero (n : Nat) : total s n (fun _ => s.zero) = s.zero := by
  induction n with
  | zero => rfl
  | succ n ih => exact (congrArg (fun x => s.add x s.zero) ih).trans (s.empty _)

theorem cross (a b c d : X) :
    s.add (s.add a b) (s.add c d) = s.add (s.add a c) (s.add b d) := by
  rw [s.assoc,← s.assoc b,s.commute b c,s.assoc c,s.assoc]

theorem add (n : Nat) (f g : Vec X) :
    total s n (fun i => s.add (f i) (g i)) = s.add (total s n f) (total s n g) := by
  induction n with
  | zero => exact (s.empty _).symm
  | succ n ih =>
    rw [total,ih,total,total]
    exact cross _ _ _ _ _

theorem times (n : Nat) (a : X) (f : Vec X) :
    s.mul a (total s n f) = total s n (fun i => s.mul a (f i)) := by
  induction n with
  | zero => exact s.absorb _
  | succ n ih => rw [total,s.expand,ih,total]

theorem transpose (m n : Nat) (f : Matrix X) :
    total s m (fun i => total s n (f i)) =
    total s n (fun j => total s m (fun i => f i j)) := by
  induction m with
  | zero => exact (zero s n).symm
  | succ m ih =>
    rw [total,ih]
    exact (add s n (fun j => total s m (fun i => f i j)) (f m)).symm

def dot (n : Nat) (v x : Vec X) := total s n (fun i => s.mul (v i) (x i))
def applyTo (n : Nat) (a : Matrix X) (x : Vec X) (i : Nat) := dot s n (a i) x
def left (n : Nat) (v : Vec X) (a : Matrix X) (j : Nat) :=
  dot s n v (fun i => a i j)

theorem shift (n : Nat) (v : Vec X) (a : Matrix X) (x : Vec X) :
    dot s n v (applyTo s n a x) = dot s n (left s n v a) x := by
  let t : Matrix X := fun i j => s.mul (v i) (s.mul (a i j) (x j))
  apply Eq.trans _ (Eq.trans (transpose s n n t) _)
  · apply agree
    intro i _
    exact times _ _ _ _
  · apply agree
    intro j _
    change _ = s.mul (total s n (fun i => s.mul (v i) (a i j))) (x j)
    rw [s.times,times]
    apply agree
    intro i _
    exact (s.group _ _ _).symm.trans (s.times _ _)

def unit (j i : Nat) := if i = j then s.one else s.zero

theorem off (i j : Nat) (h : i ≠ j) : unit s j i = s.zero := by
  unfold unit
  split
  · rename_i e; exact False.elim (h e)
  · rfl

theorem onDiag (j : Nat) : unit s j j = s.one := by
  unfold unit
  split
  · rfl
  · rename_i h; exact False.elim (h rfl)

theorem basis (n j : Nat) (v : Vec X) (lt : j < n) : dot s n v (unit s j) = v j := by
  unfold dot
  induction n with
  | zero => exact False.elim (Nat.not_lt_zero _ lt)
  | succ n ih =>
    rw [total]
    cases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ lt) with
    | inl e =>
      cases e
      have vanish := agree s j (fun i => s.mul (v i) (unit s j i)) (fun _ => s.zero)
        (fun i h => (congrArg (s.mul (v i)) (off s i j (Nat.ne_of_lt h))).trans (s.absorb _))
      rw [vanish,zero,onDiag,s.unit,s.empty]
    | inr l =>
      rw [ih l,off s n j (fun e => Nat.ne_of_lt l e.symm),s.absorb,s.commute,s.empty]

def Conserves (n : Nat) (v : Vec X) (a : Matrix X) :=
  ∀ x, dot s n v (applyTo s n a x) = dot s n v x

theorem fixed (n : Nat) (v : Vec X) (a : Matrix X) :
    Conserves s n v a ↔ ∀ j, j < n → left s n v a j = v j := by
  constructor
  · intro h j lt
    exact (basis s n j _ lt).symm.trans ((shift s n v a _).symm.trans
      ((h _).trans (basis s n j _ lt)))
  · intro h x
    exact (shift s n v a x).trans (agree s n _ _ (fun i l =>
      congrArg (fun u => s.mul u (x i)) (h i l)))

def counts : Scalar Nat where
  zero := 0
  one := 1
  add := Nat.add
  mul := Nat.mul
  empty := Nat.zero_add
  commute := Nat.add_comm
  assoc := Nat.add_assoc
  times := Nat.mul_comm
  unit := Nat.zero_add
  absorb := Nat.mul_zero
  group := Weighted.regroup
  expand := Nat.mul_add

def volumes (i : Nat) := i+1
def swap : Matrix Nat
  | 0 => unit counts 1
  | _+1 => unit counts 0

theorem constant (k i : Nat) : applyTo counts 2 swap (fun _ => k) i = k := by
  cases i with
  | zero =>
    change 0 + (0*k) + 1*k = k
    rw [Nat.zero_mul,Nat.zero_add,Nat.mul_comm,show k*1 = k from Nat.zero_add k]
  | succ i =>
    change 0 + 1*k + 0*k = k
    rw [Nat.zero_mul,Nat.zero_add,Nat.mul_comm]
    exact Nat.zero_add k

theorem unequal : ¬Conserves counts 2 volumes swap :=
  fun h => (show 2 ≠ 1 by decide) ((fixed counts 2 volumes swap).mp h 0 (by decide))

theorem wrongSide :
    (∀ k i, applyTo counts 2 swap (fun _ => k) i = k) ∧ ¬Conserves counts 2 volumes swap :=
  ⟨constant,unequal⟩

end NyeStack.LinearMass
