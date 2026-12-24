import Convolution

/-! Generator names are typed. Each multiplier refers to one original equation.
The algebraic identity is a proof over all assignments, never a numerical fit. -/
namespace NyeStack.Generators
set_option genInjectivity false
open NyeStack.Convolution

inductive Expr (X V : Type) where
  | value (c : X)
  | variableAt (v : V)
  | sum (p q : Expr X V)
  | product (p q : Expr X V)
  | difference (p q : Expr X V)

variable {X V G : Type} (r : Coeff X) (assign : V → X)

def eval : Expr X V → X
  | .value c => c
  | .variableAt v => assign v
  | .sum p q => r.add (eval p) (eval q)
  | .product p q => r.mul (eval p) (eval q)
  | .difference p q => r.sub (eval p) (eval q)

variable (original : G → Expr X V)

def total : List (G × Expr X V) → X
  | [] => r.zero
  | (i,m) :: ms => r.add (r.mul (eval r assign m) (eval r assign (original i))) (total ms)

def Certifies (target : Expr X V) (ms : List (G × Expr X V)) :=
  ∀ e, r.eq (eval r e target) (total r e original ms)

theorem vanishing (ms : List (G × Expr X V))
    (h : ∀ i, r.eq (eval r assign (original i)) r.zero) :
    r.eq (total r assign original ms) r.zero := by
  induction ms with
  | nil => exact r.refl _
  | cons a ms ih =>
    cases a with
    | mk i m =>
      exact r.trans (r.sum (r.trans (r.prod (r.refl _) (h i)) (rightZero r _)) ih)
        (r.empty _)

theorem transfer (target : Expr X V) (ms : List (G × Expr X V))
    (id : Certifies r original target ms)
    (h : ∀ i, r.eq (eval r assign (original i)) r.zero) :
    r.eq (eval r assign target) r.zero :=
  r.trans (id assign) (vanishing r assign original ms h)

def equation (X : Type) (_ : Unit) : Expr X Bool := .variableAt true

def double (X : Type) : Expr X Bool :=
  .sum (.product (.variableAt false) (.variableAt true))
       (.product (.variableAt true) (.variableAt false))

def repeatVar (X : Type) : List (Unit × Expr X Bool) :=
  [((),.variableAt false),((),.variableAt false)]

theorem repeated :
    Certifies r (equation X) (double X) (repeatVar X) :=
  fun f => r.sum (r.refl _) (r.trans (r.times (f true) (f false)) (r.sym (finish r _)))

theorem deduced (f : Bool → X) (h : r.eq (f true) r.zero) :
    r.eq (r.add (r.mul (f false) (f true)) (r.mul (f true) (f false))) r.zero :=
  transfer r f (equation X) _ _ (repeated r) (fun _ => h)

theorem squares :
    (1 : Int) * 1 = (-1) * (-1) ∧ (1 : Int) ≠ -1 :=
  ⟨rfl,fun h => nomatch h⟩

end NyeStack.Generators
