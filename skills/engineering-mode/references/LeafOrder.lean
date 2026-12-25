/-!
Elimination with fill edges on a finite simple graph. Ranks need
only be distinct and bounded on the original vertex set. A failure
of one order is weaker than a residual obstruction to every order.
-/
namespace NyeStack.LeafOrder
set_option genInjectivity false
variable {X : Type} (V : X → Prop) (E : X → X → Prop) (r : X → Nat)

def Simple := (∀ x, ¬E x x) ∧ ∀ x y, E x y → E y x
def Order := (∃ n, ∀ x, V x → r x < n) ∧ ∀ x y, V x → V y → r x = r y → x=y
def Thin (F : X → X → Prop) (x : X) :=
  ∀ y z, V y → V z → r x < r y → r x < r z → F x y → F x z → y=z
def Accept := Order V r ∧ ∀ x, V x → Thin V r E x

def stage : Nat → X → X → Prop
  | 0 => E
  | k+1 => fun a b => stage k a b ∨
    (a ≠ b ∧ ∃ x, V x ∧ r x = k ∧ stage k x a ∧ stage k x b)
def Narrow := Order V r ∧ ∀ x, V x → Thin V r (stage V E r (r x)) x
def Residual (C : X → Prop) := (∃ x, C x) ∧
  ∀ x, C x → V x ∧ ∃ y z, C y ∧ C z ∧ E x y ∧ E x z ∧ y ≠ z

theorem keep (a b : X) (k : Nat) (h : E a b) : stage V E r k a b := by
  induction k with
  | zero => exact h
  | succ _ ih => exact .inl ih

theorem noFill (h : Accept V E r) (a b : X) (u : V a) (v : V b) (k : Nat)
    (l : k ≤ r a) (m : k ≤ r b) (e : stage V E r k a b) : E a b := by
  induction k generalizing a b with
  | zero => exact e
  | succ k ih =>
    have down := fun i (z : k+1 ≤ i) => Nat.le_trans (Nat.le_succ _) z
    rcases e with old|⟨ne,x,g,t,p,q⟩
    · exact ih a b u v (down _ l) (down _ m) old
    · have f := h.2 x g a b u v (t.symm ▸ l) (t.symm ▸ m)
      exact False.elim (ne (f (ih x a g u (Nat.le_of_eq t.symm) (down _ l) p)
        (ih x b g v (Nat.le_of_eq t.symm) (down _ m) q)))

theorem certify : Accept V E r ↔ Narrow V E r := by
  constructor
  · intro h
    refine ⟨h.1,?_⟩
    intro x u y z a b l m p q
    exact h.2 x u y z a b l m
      (noFill V E r h _ _ u a _ (Nat.le_refl _) (Nat.le_of_lt l) p)
      (noFill V E r h _ _ u b _ (Nat.le_refl _) (Nat.le_of_lt m) q)
  · intro h
    exact ⟨h.1,fun x u y z a b l m p q => h.2 x u y z a b l m
      (keep V E r _ _ _ p) (keep V E r _ _ _ q)⟩

theorem obstruct (s : Simple E) (C : X → Prop) (w : Residual V E C) :
    ¬ Narrow V E r := by
  intro t
  have h := (certify V E r).mpr t
  have no : ∀ n x, C x → r x < n → False := by
    intro n
    induction n with
    | zero => exact fun _ _ l => Nat.not_lt_zero _ l
    | succ n ih =>
      intro x c l
      obtain ⟨u,y,z,a,b,p,q,ne⟩ := w.2 x c
      have higher : ∀ j, C j → E x j → r x < r j := by
        intro j v e
        cases Nat.lt_or_ge (r x) (r j) with
        | inl lt => exact lt
        | inr ge =>
          cases Nat.eq_or_lt_of_le ge with
          | inl eq =>
            have g := h.1.2 j x (w.2 j v).1 u eq
            rw [g] at e
            exact False.elim (s.1 x e)
          | inr lt => exact False.elim (ih j v (Nat.lt_of_lt_of_le lt (Nat.le_of_lt_succ l)))
      exact ne (h.2 x u y z (w.2 y a).1 (w.2 z b).1 (higher y a p) (higher z b q) p q)
  obtain ⟨x,c⟩ := w.1
  exact no _ x c (Nat.lt_succ_self _)

def line (x y : Nat) := x+1=y ∨ y+1=x
def flip : Nat → Nat
  | 0 => 1
  | 1 => 0
  | n+2 => n+2

theorem path (n : Nat) : Narrow (fun x => x < n) line (fun x => x) := by
  apply (certify _ _ _).mp
  refine ⟨⟨⟨n,fun _ h => h⟩,fun _ _ _ _ e => e⟩,?_⟩
  intro x _ y z _ _ h k a b
  have right : ∀ t, x < t → line x t → x+1=t := by
    intro t g q
    rcases q with e|e
    · exact e
    · exact False.elim (Nat.ne_of_lt (Nat.lt_trans g (Nat.lt_succ_self _)) e.symm)
  exact (right y h a).symm.trans (right z k b)

theorem defective :
    Narrow (fun x => x < 4) line (fun x => x) ∧ ¬ Accept (fun x => x < 4) line flip :=
  ⟨path 4,fun h => (by decide : (0 : Nat) ≠ 2) (h.2 1 (by decide) 0 2
    (by decide) (by decide) (by decide) (by decide) (.inr rfl) (.inl rfl))⟩

def tile (a b : Bool × Bool) :=
  (a.1 ≠ b.1 ∧ a.2 = b.2) ∨ (a.1 = b.1 ∧ a.2 ≠ b.2)

theorem square (rank : Bool × Bool → Nat) : ¬Narrow (fun _ => True) tile rank := by
  have s : Simple tile := by
    refine ⟨fun _ p => ?_,?_⟩
    · rcases p with a|a
      · exact a.1 rfl
      · exact a.2 rfl
    · intro a b p
      rcases p with ⟨n,h⟩|⟨h,n⟩
      · exact .inl ⟨fun e => n e.symm,h.symm⟩
      · exact .inr ⟨h.symm,fun e => n e.symm⟩
  apply obstruct _ _ _ s (fun _ => True)
  refine ⟨⟨(false,false),trivial⟩,?_⟩
  rintro ⟨a,b⟩ _
  refine ⟨trivial,(!a,b),(a,!b),trivial,trivial,?_,?_,?_⟩
  · exact .inl ⟨by change a ≠ (!a); cases a <;> decide,rfl⟩
  · exact .inr ⟨rfl,by change b ≠ (!b); cases b <;> decide⟩
  · exact fun e => (by cases a <;> decide : (!a) ≠ a) (congrArg Prod.fst e)

end NyeStack.LeafOrder
