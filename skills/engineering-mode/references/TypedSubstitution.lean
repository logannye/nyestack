/-! Simply typed lambda calculus with de Bruijn indices. Reduction is allowed
    beneath abstractions and in either argument, so the theorem covers weak
    evaluation strategies that select a subset of these steps. -/
namespace NyeStack.TypedSubstitution
set_option genInjectivity false

inductive Ty where
  | base
  | arr : Ty → Ty → Ty

inductive Term where
  | var : Nat → Term
  | lam : Term → Term
  | app : Term → Term → Term

abbrev Context := List Ty

def At : Context → Nat → Ty → Prop
  | [], _, _ => False
  | t :: _, 0, a => t = a
  | _ :: g, .succ i, a => At g i a

inductive Typed : Context → Term → Ty → Prop where
  | var : At g i a → Typed g (.var i) a
  | lam : Typed (a :: g) b r → Typed g (.lam b) (.arr a r)
  | app : Typed g f (.arr a r) → Typed g x a → Typed g (.app f x) r

def shift (ρ : Nat → Nat) : Nat → Nat
  | 0 => 0
  | .succ i => .succ (ρ i)

def rename (ρ : Nat → Nat) : Term → Term
  | .var i => .var (ρ i)
  | .lam b => .lam (rename (shift ρ) b)
  | .app f x => .app (rename ρ f) (rename ρ x)

def up (σ : Nat → Term) : Nat → Term
  | 0 => .var 0
  | .succ i => rename Nat.succ (σ i)

def subst (σ : Nat → Term) : Term → Term
  | .var i => σ i
  | .lam b => .lam (subst (up σ) b)
  | .app f x => .app (subst σ f) (subst σ x)

def plug (x : Term) : Nat → Term
  | 0 => x
  | .succ i => .var i

inductive Step : Term → Term → Prop where
  | beta : Step (.app (.lam body) x) (subst (plug x) body)
  | left : Step f g → Step (.app f x) (.app g x)
  | right : Step x y → Step (.app f x) (.app f y)
  | under : Step x y → Step (.lam x) (.lam y)

inductive Eval : Term → Term → Prop where
  | done : Eval x x
  | more : Step x y → Eval y z → Eval x z

variable {g d : Context} {x y : Term} {a : Ty}

theorem weaken (h : Typed g x a) (ρ : Nat → Nat)
    (ok : ∀ i t, At g i t → At d (ρ i) t) : Typed d (rename ρ x) a := by
  induction h generalizing d ρ with
  | var e => exact .var (ok _ _ e)
  | app _ _ l r => exact .app (l ρ ok) (r ρ ok)
  | lam _ k =>
    apply Typed.lam
    apply k (shift ρ)
    intro i t e
    cases i with
    | zero => exact e
    | succ j => exact ok j t e

theorem substitution (h : Typed g x a) (σ : Nat → Term)
    (ok : ∀ i t, At g i t → Typed d (σ i) t) : Typed d (subst σ x) a := by
  induction h generalizing d σ with
  | var e => exact ok _ _ e
  | app _ _ l r => exact .app (l σ ok) (r σ ok)
  | lam _ k =>
    apply Typed.lam
    apply k (up σ)
    intro i t e
    cases i with
    | zero => exact .var e
    | succ j => exact weaken (ok j t e) Nat.succ (fun _ _ e => e)

theorem step (s : Step x y) (h : Typed g x a) : Typed g y a := by
  induction s generalizing g a with
  | beta =>
    cases h with
    | app f arg =>
      cases f with
      | lam body =>
        apply substitution body
        intro i t e
        cases i with
        | zero => exact (show _ = t from e) ▸ arg
        | succ j => exact .var e
  | left _ k => cases h with | app l r => exact .app (k l) r
  | right _ k => cases h with | app l r => exact .app l (k r)
  | under _ k => cases h with | lam t => exact .lam (k t)

theorem preservation (s : Eval x y) (h : Typed g x a) : Typed g y a := by
  induction s with
  | done => exact h
  | more l _ k => exact k (step l h)

/-- The free variable has base type. The intervening binder has function type.
    Without shifting, substitution would return that binder instead. -/
def fn := Ty.arr .base .base
def source := Term.app (.lam (.lam (.var 1))) (.var 0)

theorem capture :
    Typed [.base] source (.arr fn .base) ∧ Step source (.lam (.var 1)) ∧
      ¬Typed [.base] (.lam (.var 0)) (.arr fn .base) := by
  unfold source
  refine ⟨.app (a := .base) (.lam (.lam (.var rfl))) (.var rfl),.beta,?_⟩
  intro h
  cases h with
  | lam t =>
    cases t with
    | var e => nomatch (show fn = .base from e)

end NyeStack.TypedSubstitution
