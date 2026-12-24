/-! A pure total language. One natural input. Subtraction truncates at zero. -/
namespace NyeStack.Semantics
set_option genInjectivity false

inductive Op where
  | add
  | mul
  | sub

def applyOp : Op → Nat → Nat → Nat
  | .add => Nat.add
  | .mul => Nat.mul
  | .sub => Nat.sub

inductive Term where
  | input
  | lit (n : Nat)
  | bin (op : Op) (l r : Term)

def eval (x : Nat) : Term → Nat
  | .input => x
  | .lit n => n
  | .bin o l r => applyOp o (eval x l) (eval x r)

/-- Rules specify the arithmetic directly. -/
inductive Derives (x : Nat) : Term → Nat → Prop where
  | input : Derives x .input x
  | lit (n : Nat) : Derives x (.lit n) n
  | add {l r u v} : Derives x l u → Derives x r v → Derives x (.bin .add l r) (u + v)
  | mul {l r u v} : Derives x l u → Derives x r v → Derives x (.bin .mul l r) (u * v)
  | sub {l r u v} : Derives x l u → Derives x r v → Derives x (.bin .sub l r) (u - v)

theorem total (x : Nat) (t : Term) : Derives x t (eval x t) := by
  induction t with
  | input => exact .input
  | lit n => exact .lit n
  | bin o _ _ l r =>
    cases o with
    | add => exact .add l r
    | mul => exact .mul l r
    | sub => exact .sub l r

theorem exactResult {x : Nat} {t : Term} {y : Nat} : Derives x t y ↔ eval x t = y := by
  constructor
  · intro d
    induction d with
    | input => rfl
    | lit => rfl
    | add _ _ l r => exact congr (congrArg Nat.add l) r
    | mul _ _ l r => exact congr (congrArg Nat.mul l) r
    | sub _ _ l r => exact congr (congrArg Nat.sub l) r
  · intro e
    cases e
    exact total x t

theorem deterministic {x y z : Nat} {t : Term} (a : Derives x t y) (b : Derives x t z) : y = z :=
  (exactResult.mp a).symm.trans (exactResult.mp b)

inductive Context where
  | hole
  | left (op : Op) (c : Context) (right : Term)
  | right (op : Op) (left : Term) (c : Context)

def plug (t : Term) : Context → Term
  | .hole => t
  | .left o c r => .bin o (plug t c) r
  | .right o l c => .bin o l (plug t c)

def Equal (s t : Term) := ∀ x, eval x s = eval x t

theorem replace {s t : Term} (h : Equal s t) (c : Context) : Equal (plug s c) (plug t c) := by
  intro x
  induction c with
  | hole => exact h x
  | left o c r ih => exact congrArg (fun v => applyOp o v (eval x r)) ih
  | right o l c ih => exact congrArg (applyOp o (eval x l)) ih

theorem contextual (s t : Term) :
    Equal s t ↔ ∀ c x y, Derives x (plug s c) y ↔ Derives x (plug t c) y := by
  constructor
  · intro h c x y
    exact exactResult.trans ((iff_of_eq (congrArg (fun v => v = y) (replace h c x))).trans
      exactResult.symm)
  · intro h x
    exact (exactResult.mp ((h .hole x _).mp (total x s))).symm

theorem oneInput :
    eval 0 .input = eval 0 (.lit 0) ∧ ¬Equal .input (.lit 0) :=
  ⟨rfl,fun h => Nat.noConfusion (h 1)⟩

end NyeStack.Semantics
