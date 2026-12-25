import LinearMass
/-!
Coefficients run from constant term upward. Synthetic division
uses an equality between sums, avoiding subtraction. The proof
requires a zero-or-invertible dichotomy and the displayed scalar
laws. It gives the formal coefficient conclusion, not just agreement
of the induced functions on the tested domain.
-/
namespace NyeStack.HittingSet
set_option genInjectivity false
open LinearMass
variable {X : Type} (s : Scalar X)

def Units := ∀ x, x=s.zero ∨ ∃ y, s.mul x y = s.one
def eval (x : X) : List X → X
  | [] => s.zero
  | c::cs => s.add c (s.mul x (eval x cs))
def quotient (r : X) : List X → List X
  | [] => []
  | c::cs => eval s r (c::cs) :: quotient r cs
def All (P : X → Prop) : List X → Prop
  | [] => True
  | x::xs => P x ∧ All P xs
def Distinct : List X → Prop
  | [] => True
  | x::xs => All (fun y => x ≠ y) xs ∧ Distinct xs
def Null := All (fun x => x=s.zero)
def Roots (cs : List X) := All (fun x => eval s x cs = s.zero)

theorem unfoldEval (x a : X) (cs : List X) :
    eval s x (a::cs) = s.add a (s.mul x (eval s x cs)) := rfl

theorem size (r : X) (cs : List X) : (quotient s r cs).length = cs.length := by
  induction cs with
  | nil => rfl
  | cons _ _ ih => exact congrArg Nat.succ ih

theorem zero (cs : List X) (h : Null s cs) (x : X) : eval s x cs = s.zero := by
  induction cs with
  | nil => rfl
  | cons a cs ih =>
    rw [unfoldEval,h.1,ih h.2,s.absorb,s.empty]

theorem head (a r : X) (cs : List X) (z : Null s cs) (e : eval s r (a::cs) = s.zero) :
    Null s (a::cs) := by
  rw [unfoldEval,zero s cs z,s.absorb,s.commute,s.empty] at e
  exact ⟨e,z⟩

theorem back (r : X) (cs : List X) (h : Null s (quotient s r cs)) : Null s cs := by
  induction cs with
  | nil => exact trivial
  | cons a cs ih => exact head s a r cs (ih h.2) h.1

theorem swap (x y z : X) : s.mul x (s.mul y z) = s.mul y (s.mul x z) := by
  rw [← s.group,s.times x y,s.group]

theorem identity (a r x : X) (cs : List X) :
    s.add (eval s x (a::cs)) (s.mul r (eval s x (quotient s r cs))) =
    s.add (eval s r (a::cs)) (s.mul x (eval s x (quotient s r cs))) := by
  induction cs generalizing a with
  | nil =>
    change s.add (s.add a (s.mul x s.zero)) (s.mul r s.zero) =
      s.add (s.add a (s.mul r s.zero)) (s.mul x s.zero)
    rw [s.absorb,s.absorb]
  | cons b cs ih =>
    let t := eval s x (quotient s r cs)
    let q := eval s x (quotient s r (b::cs))
    have w : q = s.add (eval s r (b::cs)) (s.mul x t) := rfl
    have v : q = s.add (eval s x (b::cs)) (s.mul r t) := (ih b).symm
    have left : s.mul r q =
        s.add (s.mul r (eval s r (b::cs))) (s.mul x (s.mul r t)) := by
      rw [w,s.expand,swap s r x t]
    have right : s.mul x q =
        s.add (s.mul x (eval s x (b::cs))) (s.mul x (s.mul r t)) := by rw [v,s.expand]
    rw [unfoldEval s x a,unfoldEval s r a,left,right,s.assoc a,s.assoc a,
      ← s.assoc (s.mul x _),s.commute (s.mul x (eval s x (b::cs))) (s.mul r _),s.assoc]

theorem cancel (u : Units s) (x y z : X) (h : x ≠ y) (e : s.mul x z = s.mul y z) :
    z = s.zero := by
  rcases u z with v|⟨w,v⟩
  · exact v
  apply False.elim
  apply h
  have p := congrArg (fun t => s.mul t w) e
  change s.mul (s.mul x z) w = s.mul (s.mul y z) w at p
  rw [s.group,s.group,v,s.unit,s.unit] at p
  exact p

theorem other (u : Units s) (a r x : X) (cs : List X) (h : r ≠ x)
    (f : eval s r (a::cs) = s.zero) (g : eval s x (a::cs) = s.zero) :
    eval s x (quotient s r cs) = s.zero := by
  have v := identity s a r x cs
  rw [g,f,s.empty,s.empty] at v
  exact cancel s u _ _ _ h v

theorem drop (u : Units s) (a r : X) (cs xs : List X)
    (f : eval s r (a::cs) = s.zero) (h : All (fun x => r ≠ x) xs)
    (v : Roots s (a::cs) xs) : Roots s (quotient s r cs) xs := by
  induction xs with
  | nil => exact trivial
  | cons x xs ih => exact ⟨other s u a r x cs h.1 f v.1,ih h.2 v.2⟩

theorem hit (u : Units s) (cs xs : List X) (l : cs.length ≤ xs.length)
    (d : Distinct xs) (h : Roots s cs xs) : Null s cs := by
  induction xs generalizing cs with
  | nil =>
    cases cs with
    | nil => exact trivial
    | cons _ _ => exact False.elim (Nat.not_lt_zero _ l)
  | cons r xs ih =>
    cases cs with
    | nil => exact trivial
    | cons a cs =>
      have z := Nat.le_of_succ_le_succ l
      have low : (quotient s r cs).length ≤ xs.length := by rw [size]; exact z
      exact head s a r cs (back s r cs (ih _ low d.2 (drop s u a r cs xs h.1 d.1 h.2))) h.1

theorem anywhere (u : Units s) (cs xs : List X) (l : cs.length ≤ xs.length)
    (d : Distinct xs) (h : Roots s cs xs) (x : X) : eval s x cs = s.zero :=
  zero s cs (hit s u cs xs l d h) x

end NyeStack.HittingSet
