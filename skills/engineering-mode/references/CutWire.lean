import Retained

/-! Normalized scalar rows and the predicate fencing one local checkpoint.
Digest identifiers refer to exact values interned by the owner. -/
namespace NyeStack.Retained
set_option genInjectivity false

abbrev Wire := Nat × Nat × Nat × Nat
def ceiling := 9223372036854775808

def fits (e : Event) : Prop :=
  e.key < ceiling ∧ 0 < e.revision ∧ e.revision < ceiling ∧ e.value.getD 0 < ceiling

def pack (e : Event) : Wire :=
  (e.key,e.revision,match e.value with
  | none => (0,0)
  | some v => (1,v))

def unpack (w : Wire) : Option Event :=
  let ev : Event := ⟨w.1,w.2.1,if w.2.2.1 = 0 then none else some w.2.2.2⟩
  if w.1 < ceiling ∧ 0 < w.2.1 ∧ w.2.1 < ceiling ∧ w.2.2.2 < ceiling ∧
      ((w.2.2.1 = 0 ∧ w.2.2.2 = 0) ∨ w.2.2.1 = 1) then some ev else none

theorem onTrue {p : Prop} [Decidable p] (h : p) {α : Type} {x y : α} :
    (if p then x else y) = x := by
  split
  · rfl
  · contradiction

theorem decodes (e : Event) (h : fits e) : unpack (pack e) = some e := by
  rcases e with ⟨k,r,_ | v⟩
  · have ok : k < ceiling ∧ 0 < r ∧ r < ceiling ∧ 0 < ceiling ∧
        ((0 = (0:Nat) ∧ 0 = (0:Nat)) ∨ 0 = (1:Nat)) :=
      ⟨h.1,h.2.1,h.2.2.1,h.2.2.2,.inl ⟨rfl,rfl⟩⟩
    unfold unpack
    dsimp only [pack]
    exact onTrue ok
  · have ok : k < ceiling ∧ 0 < r ∧ r < ceiling ∧ v < ceiling ∧
        ((1 = (0:Nat) ∧ v = 0) ∨ 1 = (1:Nat)) := ⟨h.1,h.2.1,h.2.2.1,h.2.2.2,.inr rfl⟩
    unfold unpack
    dsimp only [pack]
    exact onTrue ok

theorem canonical (w : Wire) (e : Event) (ok : unpack w = some e) :
    fits e ∧ pack e = w := by
  rcases w with ⟨k,r,tag,n⟩
  unfold unpack at ok
  dsimp only at ok
  split at ok
  · next allowed =>
    cases ok
    obtain ⟨a,b,c,d,h⟩ := allowed
    rcases h with ⟨rfl,rfl⟩ | rfl
    · exact ⟨⟨a,b,c,d⟩,rfl⟩
    · exact ⟨⟨a,b,c,d⟩,rfl⟩
  · cases ok

structure Head where
  scope : Nat
  epoch : Nat
  token : Nat
  rows : Nat
  applied : Nat
  prefixId : Nat

structure Update where
  parent : Nat
  expectedPrefix : Nat
  fresh : Head
  length : Nat
  expires : Nat

abbrev Extends (h : Head) (u : Update) (time : Nat) :=
  u.parent = h.token ∧ u.expectedPrefix = h.prefixId ∧ u.fresh.scope = h.scope ∧
  h.epoch < u.fresh.epoch ∧ time < u.expires ∧ h.rows ≤ u.fresh.rows ∧
  h.applied ≤ u.fresh.applied ∧ u.fresh.applied ≤ u.length

def accepts (h : Head) (u : Update) (time : Nat) :=
  decide (u.parent = h.token ∧ u.expectedPrefix = h.prefixId ∧ u.fresh.scope = h.scope ∧
    h.epoch < u.fresh.epoch ∧ time < u.expires ∧ h.rows ≤ u.fresh.rows ∧
    h.applied ≤ u.fresh.applied ∧ u.fresh.applied ≤ u.length)

theorem fenced (h : Head) (u : Update) (time : Nat) :
    accepts h u time = true ↔ Extends h u time :=
  ⟨fun yes => of_decide_eq_true yes,fun ok => decide_eq_true ok⟩

theorem stale (h : Head) (u : Update) (time : Nat)
    (old : u.fresh.epoch ≤ h.epoch) :
    accepts h u time ≠ true :=
  fun h' => Nat.not_lt_of_ge old ((fenced _ _ _).mp h').2.2.2.1

theorem fork (h : Head) (u : Update) (time : Nat) (other : u.expectedPrefix ≠ h.prefixId) :
    accepts h u time ≠ true :=
  fun h' => other ((fenced _ _ _).mp h').2.1

theorem noSecondWriter (h : Head) (u v : Update) (time : Nat)
    (parent : v.parent = h.token) (advance : u.fresh.token ≠ h.token) :
    accepts u.fresh v time ≠ true :=
  fun ok => advance (((fenced _ _ _).mp ok).1.symm.trans parent)

end NyeStack.Retained
