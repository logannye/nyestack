/-!
A path may wait. Sending and receiving at the same time on consecutive
edges is allowed, but each transit strictly advances time. A certified
arrival table can be checked in any order.
-/
namespace NyeStack.ContactPath
set_option genInjectivity false

variable {S : Type}
abbrev Contacts (S : Type) := S → S → Nat → Nat → Prop

inductive Path (events : Contacts S) (source : S) : S → Nat → Prop
  | here : Path events source source 0
  | next {x y t d a} : Path events source x t → events x y d a →
      t ≤ d → d < a → Path events source y a

def byTime (row : S → Option Nat) (x : S) (t : Nat) :=
  ∃ a, row x = some a ∧ a ≤ t

variable (events : Contacts S) (source : S) (limit : Nat) (row : S → Option Nat)

structure Table : Prop where
  root : row source = some 0
  closed : ∀ {x y d a}, events x y d a → d < a → a ≤ limit →
           byTime row x d → byTime row y a
  paths : ∀ {x a}, row x = some a → Path events source x a ∧ a ≤ limit

theorem lower (t : Table events source limit row) {x : S} {a : Nat}
    (p : Path events source x a) (bound : a ≤ limit) : byTime row x a := by
  induction p with
  | here => exact ⟨0,t.root,Nat.le_refl _⟩
  | next _ e le lt ih =>
    have k := Nat.le_trans (Nat.le_of_lt lt) bound
    obtain ⟨b,h,u⟩ := ih (Nat.le_trans le k)
    exact t.closed e lt bound ⟨b,h,Nat.le_trans u le⟩

theorem earliest (t : Table events source limit row) (x : S) (a : Nat) :
    row x = some a ↔ Path events source x a ∧ a ≤ limit ∧
      ∀ b, Path events source x b → a ≤ b := by
  constructor
  · intro h
    obtain ⟨p,v⟩ := t.paths h
    refine ⟨p,v,fun b pb => ?_⟩
    cases Nat.le_total b limit with
    | inl le =>
      obtain ⟨c,e,l⟩ := lower events source limit row t pb le
      exact (Option.some.inj (e.symm.trans h)) ▸ l
    | inr le => exact Nat.le_trans v le
  · rintro ⟨p,u,v⟩
    obtain ⟨c,h,l⟩ := lower events source limit row t p u
    have z := Nat.le_antisymm l (v c (t.paths h).1)
    exact h.trans (congrArg some z)

theorem missed (t : Table events source limit row) (x : S) :
    row x = none ↔ ¬∃ b, Path events source x b ∧ b ≤ limit := by
  constructor
  · rintro h ⟨b,p,u⟩
    obtain ⟨c,e,_⟩ := lower events source limit row t p u
    cases h.symm.trans e
  · intro h
    cases e : row x with
    | none => rfl
    | some n => exact False.elim (h ⟨n,t.paths e⟩)

inductive Node where | send | relay | receive
open Node

inductive Transfer (d : Nat) : Contacts Node
  | first : Transfer d send relay 2 3
  | second : Transfer d relay receive d (d+1)

def before : Node → Option Nat
  | send => some 0
  | relay => some 3
  | receive => none

def after : Node → Option Nat
  | send => some 0
  | relay => some 3
  | receive => some 4

theorem reversed : Table (Transfer 0) send 3 before := by
  refine ⟨rfl,?_,?_⟩
  · intro x y d a e _ _ h
    cases e with
    | first => exact ⟨3,rfl,Nat.le_refl 3⟩
    | second =>
      obtain ⟨n,p,t⟩ := h
      have q : 3 = n := Option.some.inj p
      exact False.elim ((by decide : ¬3 ≤ 0) (q.symm ▸ t))
  · intro x a e
    cases x with
    | send =>
      have h : 0 = a := Option.some.inj e
      exact h ▸ ⟨.here,Nat.zero_le _⟩
    | relay =>
      have h : 3 = a := Option.some.inj e
      exact h ▸ ⟨.next .here .first (Nat.zero_le _) (by decide),Nat.le_refl _⟩
    | receive => cases e

theorem noEarlySend :
    ¬∃ b, Path (Transfer 0) send receive b ∧ b ≤ 3 :=
  (missed _ _ _ _ reversed receive).mp rfl

theorem ordered : Table (Transfer 3) send 4 after := by
  refine ⟨rfl,?_,?_⟩
  · intro x y d a e _ _ _
    cases e
    · exact ⟨3,rfl,Nat.le_refl _⟩
    · exact ⟨4,rfl,Nat.le_refl _⟩
  · intro x a e
    have p : Path (Transfer 3) send relay 3 := .next .here .first (Nat.zero_le _) (by decide)
    cases x with
    | send =>
      have h : 0 = a := Option.some.inj e
      exact h ▸ ⟨.here,Nat.zero_le _⟩
    | relay =>
      have h : 3 = a := Option.some.inj e
      exact h ▸ ⟨p,by decide⟩
    | receive =>
      have h : 4 = a := Option.some.inj e
      exact h ▸ ⟨.next p .second (Nat.le_refl _) (by decide),Nat.le_refl _⟩

theorem firstArrival :
    Path (Transfer 3) send receive 4 ∧ ∀ b, Path (Transfer 3) send receive b → 4 ≤ b :=
  let h := (earliest _ _ _ _ ordered receive 4).mp rfl
  ⟨h.1,h.2.2⟩

end NyeStack.ContactPath
