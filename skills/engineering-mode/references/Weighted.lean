/-!
Constructive probability on finite weighted lists. Expectations are exact
numerator and positive denominator pairs. The conditional measures in
a mixture must be on a common denominator before their rows are pooled.
-/
namespace NyeStack.Weighted
set_option genInjectivity false

abbrev Rows (X : Type) := List (X × Nat)
variable {X Y : Type}

def integral (f : X → Nat) : Rows X → Nat
  | [] => 0
  | (x,w) :: xs => w * f x + integral f xs

def mass (xs : Rows X) := integral (fun _ => 1) xs

structure Law (X : Type) where
  rows : Rows X
  positive : 0 < mass rows

def expectation (p : Law X) (f : X → Nat) := (integral f p.rows,mass p.rows)

def pure (x : X) : Law X := ⟨[(x,1)],Nat.zero_lt_succ 0⟩

def add (w : Nat) (more : Rows Y) : Rows Y → Rows Y
  | [] => more
  | (y,v) :: ys => (y,w*v) :: add w more ys

def pool (k : X → Law Y) : Rows X → Rows Y
  | [] => []
  | (x,w) :: xs => add w (pool k xs) (k x).rows

theorem regroup (u v w : Nat) : u * v * w = u * (v * w) := by
  induction w with
  | zero => rfl
  | succ w ih => rw [Nat.mul_succ,Nat.mul_succ v,Nat.mul_add,ih]

theorem linear (w : Nat) (ys more : Rows Y) (f : Y → Nat) :
    integral f (add w more ys) = w * integral f ys + integral f more := by
  induction ys with
  | nil => exact (Nat.zero_add _).symm
  | cons r rs ih =>
    obtain ⟨y,v⟩ := r
    change w*v*f y + integral f (add w more rs) =
      w * (v*f y + integral f rs) + integral f more
    rw [ih,regroup,Nat.mul_add,Nat.add_assoc]

theorem tower (k : X → Law Y) (rows : Rows X) (f : Y → Nat) :
    integral f (pool k rows) = integral (fun x => integral f (k x).rows) rows := by
  induction rows with
  | nil => rfl
  | cons r rs ih =>
    obtain ⟨x,w⟩ := r
    rw [pool,linear,ih]
    rfl

theorem constant (f : X → Nat) (d : Nat) (h : ∀ x, f x = d) (xs : Rows X) :
    integral f xs = d * mass xs := by
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    obtain ⟨x,w⟩ := r
    have one : w*1 = w := Nat.zero_add w
    change w * f x + integral f rs = d * (w*1 + mass rs)
    rw [h,ih,one,Nat.mul_add,Nat.mul_comm w d]

structure Kernel (X Y : Type) where
  atRow : X → Law Y
  denominator : Nat
  nonzero : 0 < denominator
  common : ∀ x, mass (atRow x).rows = denominator

theorem normalization (p : Law X) (k : Kernel X Y) :
    mass (pool k.atRow p.rows) = k.denominator * mass p.rows :=
  (tower k.atRow p.rows (fun _ => 1)).trans
    (constant (fun x => mass (k.atRow x).rows) k.denominator k.common p.rows)

def mix (p : Law X) (k : Kernel X Y) : Law Y where
  rows := pool k.atRow p.rows
  positive := by
    rw [normalization]
    exact Nat.mul_pos k.nonzero p.positive

theorem expectationMix (p : Law X) (k : Kernel X Y) (f : Y → Nat) :
    expectation (mix p k) f =
      (integral (fun x => (expectation (k.atRow x) f).1) p.rows,k.denominator * mass p.rows) := by
  change (integral f (pool k.atRow p.rows),mass (pool k.atRow p.rows)) = _
  rw [tower,normalization]
  rfl

def deterministic (f : X → Y) : Kernel X Y where
  atRow x := pure (f x)
  denominator := 1
  nonzero := Nat.zero_lt_succ 0
  common _ := rfl

theorem image (p : Law X) (f : X → Y) (g : Y → Nat) :
    expectation (mix p (deterministic f)) g = expectation p (fun x => g (f x)) := by
  rw [expectationMix]
  change (integral (fun x => 1 * g (f x) + 0) p.rows,1 * mass p.rows) = _
  have one (n : Nat) : 1*n = n := (Nat.mul_comm 1 n).trans (Nat.zero_add n)
  rw [one]
  apply congrArg (fun z => (z,mass p.rows))
  generalize p.rows = xs
  induction xs with
  | nil => rfl
  | cons r rs ih =>
    obtain ⟨x,w⟩ := r
    change w * (1*g (f x) + 0) + integral (fun y => 1*g (f y) + 0) rs =
      w*g (f x) + integral (fun y => g (f y)) rs
    rw [ih,one]
    rfl

def skew : Law Bool := ⟨[(true,3),(false,1)],by decide⟩
def fair : Law Bool := ⟨[(true,1),(false,1)],by decide⟩
def score (b : Bool) := if b then 1 else 0

theorem reweight :
    expectation (mix skew (deterministic id)) score = (3,4) ∧
    expectation (mix fair (deterministic id)) score = (1,2) ∧
    (3:Nat) * 2 ≠ 1 * 4 := ⟨rfl,rfl,by decide⟩

end NyeStack.Weighted
