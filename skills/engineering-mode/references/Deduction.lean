/-! Classical propositional natural deduction. Negation abbreviates implication
    to absurdity. Open derivations retain their hypotheses in the soundness theorem. -/
namespace NyeStack.Deduction
set_option genInjectivity false

inductive Formula (Atom : Type) where
  | atom : Atom → Formula Atom
  | void : Formula Atom
  | imp : Formula Atom → Formula Atom → Formula Atom
  | both : Formula Atom → Formula Atom → Formula Atom
  | either : Formula Atom → Formula Atom → Formula Atom

variable {A : Type}
abbrev Context (A : Type) := Formula A → Prop

def add (g : Context A) (x : Formula A) : Context A := fun y => y = x ∨ g y

inductive Derive : Context A → Formula A → Prop where
  | hyp : g x → Derive g x
  | absurd : Derive g .void → Derive g x
  | intro : Derive (add g x) y → Derive g (.imp x y)
  | apply : Derive g (.imp x y) → Derive g x → Derive g y
  | pair : Derive g x → Derive g y → Derive g (.both x y)
  | left : Derive g (.both x y) → Derive g x
  | right : Derive g (.both x y) → Derive g y
  | inl : Derive g x → Derive g (.either x y)
  | inr : Derive g y → Derive g (.either x y)
  | split : Derive g (.either x y) → Derive (add g x) z → Derive (add g y) z → Derive g z
  | excluded : Derive g (.either x (.imp x .void))

def Holds (v : A → Bool) : Formula A → Prop
  | .atom x => v x = true
  | .void => False
  | .imp x y => Holds v x → Holds v y
  | .both x y => Holds v x ∧ Holds v y
  | .either x y => Holds v x ∨ Holds v y

theorem boolean (v : A → Bool) (x : Formula A) : Holds v x ∨ ¬Holds v x := by
  induction x with
  | atom a =>
    change v a = true ∨ _
    cases h : v a with
    | false => exact .inr (fun t => Bool.false_ne_true (h.symm.trans t))
    | true => exact .inl rfl
  | void => exact .inr id
  | imp _ _ h k =>
    exact h.elim (fun p => k.elim (fun q => .inl (fun _ => q))
      (fun n => .inr (fun f => n (f p)))) (fun n => .inl (fun p => (n p).elim))
  | both _ _ h k =>
    exact h.elim (fun p => k.elim (fun q => .inl ⟨p,q⟩)
      (fun n => .inr (fun t => n t.2))) (fun n => .inr (fun t => n t.1))
  | either _ _ h k =>
    exact h.elim (fun p => .inl (.inl p)) (fun n =>
      k.elim (fun q => .inl (.inr q)) (fun m => .inr (fun t => t.elim n m)))

def Models (v : A → Bool) (g : Context A) := ∀ x, g x → Holds v x

private theorem extend {v : A → Bool} {g : Context A} {x : Formula A}
    (m : Models v g) (p : Holds v x) : Models v (add g x) :=
  fun y h => h.elim (fun e => e.symm ▸ p) (m y)

theorem sound {g : Context A} {x : Formula A} (d : Derive g x) (v : A → Bool) :
    Models v g → Holds v x := by
  induction d with
  | hyp h => exact fun m => m _ h
  | absurd _ h => exact fun m => False.elim (h m)
  | intro _ h => exact fun m p => h (extend m p)
  | apply _ _ h k => exact fun m => h m (k m)
  | pair _ _ h k => exact fun m => ⟨h m,k m⟩
  | left _ h => exact fun m => (h m).1
  | right _ h => exact fun m => (h m).2
  | inl _ h => exact fun m => .inl (h m)
  | inr _ h => exact fun m => .inr (h m)
  | split _ _ _ h k l =>
    exact fun m => (h m).elim (fun p => k (extend m p)) (fun q => l (extend m q))
  | excluded => exact fun _ => boolean v _

theorem valid (x : Formula A) (d : Derive (fun _ => False) x) :
    ∀ v, Holds v x :=
  fun v => sound d v (fun _ h => h.elim)

theorem dropped : Derive (add (fun _ => False) (.atom ())) (.atom ()) ∧
    ¬Derive (fun _ => False) (.atom ()) :=
  ⟨.hyp (.inl rfl),fun d => Bool.false_ne_true (valid _ d (fun _ => false))⟩

end NyeStack.Deduction
