import InvariantTransfer

/-! Two applications of the same projection rule, with different carriers and step relations. -/
namespace NyeStack.Transfer
open InvariantTransfer
set_option genInjectivity false

/-- A nondeterministic loop may reset, idle or increment while below its bound.
    The second component records elapsed steps, which interval analysis discards. -/
def counter (limit : Int) : System (Int × Nat) where
  start p := p = (0,0)
  move p q := q.2 = p.2 + 1 ∧
    (q.1 = 0 ∨ q.1 = p.1 ∨ (p.1 < limit ∧ q.1 = p.1 + 1))

def values (limit : Int) : System Int where
  start x := x = 0
  move x y := y = 0 ∨ y = x ∨ (x < limit ∧ y = x + 1)

private theorem raise (v : Int) (h : 0 ≤ v) : 0 ≤ v + 1 := by
  cases v with
  | ofNat n => exact Int.NonNeg.mk (n+1)
  | negSucc _ => nomatch h

theorem interval (limit : Int) (positive : 0 ≤ limit) :
    ∀ p, reachable (counter limit) p → 0 ≤ p.1 ∧ p.1 ≤ limit := by
  have sim : Simulation (counter limit) (values limit) Prod.fst :=
    ⟨fun _ h => congrArg Prod.fst h, fun _ _ h => h.2⟩
  apply transport sim (fun x => 0 ≤ x ∧ x ≤ limit)
  · intro y h
    change y = 0 at h
    exact h.symm ▸ And.intro (Int.NonNeg.mk 0) positive
  · intro y z s h
    have zero : 0 ≤ (0 : Int) ∧ 0 ≤ limit := ⟨Int.NonNeg.mk 0,positive⟩
    cases h with
    | inl e => exact e.symm ▸ zero
    | inr e =>
      cases e with
      | inl a => exact a.symm ▸ s
      | inr a =>
        have up : 0 ≤ y + 1 := raise y s.1
        have ok : y + 1 ≤ limit := a.1
        exact a.2.symm ▸ And.intro up ok

/-- Abstract gate and response bits. A response is enabled only while the gate is open.
    The third bit may change freely. There is no assumption that an update occurs. -/
def signal : System (Bool × Bool × Bool) where
  start x := x.1 = false ∧ x.2.1 = false
  move x y := (y.1 = x.1 ∧ y.2.1 = x.2.1) ∨ y.2.1 = (x.1 && y.1)

def visible (x : Bool × Bool × Bool) := (x.1,x.2.1)
def screen : System (Bool × Bool) where
  start x := x.2 = false
  move x y := (y.1 = x.1 ∧ y.2 = x.2) ∨ (y.2 = true → y.1 = true)

private theorem active (a b : Bool) : (a && b) = true → b = true := by
  cases a with
  | false => exact fun h => (Bool.false_ne_true h).elim
  | true => exact fun h => h

theorem signals : Simulation signal screen visible := by
  refine ⟨fun _ h => h.2, ?_⟩
  intro x y h
  cases h with
  | inl s => exact .inl s
  | inr e =>
    apply Or.inr
    intro on
    exact active _ _ (Eq.trans e.symm on)

theorem exclusion (x : Bool × Bool × Bool) (h : reachable signal x)
    (off : x.1 = false) : ¬x.2.1 = true := by
  have safe : ∀ p, reachable signal p → (visible p).2 = true → (visible p).1 = true := by
    apply transport signals (fun y => y.2 = true → y.1 = true)
    · exact fun _ a t => (Bool.false_ne_true (Eq.trans a.symm t)).elim
    · intro p q before e
      cases e with
      | inl k => exact fun t => Eq.trans k.1 (before (Eq.trans k.2.symm t))
      | inr k => exact k
  exact fun on => Bool.false_ne_true (Eq.trans off.symm (safe x h on))

/-- Omitting a legal update can certify the wrong system. -/
def expanded : System (Bool × Bool × Bool) :=
  ⟨signal.start, fun x y => signal.move x y ∨ y = (false,true,x.2.2)⟩

theorem extra : reachable expanded (false,true,false) ∧
    ¬Simulation expanded screen visible := by
  let seed := (false,false,false)
  have beginAt : reachable expanded seed := startReached _ _ ⟨rfl,rfl⟩
  have bad : expanded.move seed (false,true,false) := .inr rfl
  refine ⟨nextReached _ _ _ beginAt bad,fun sim => ?_⟩
  cases sim.forward _ _ bad with
  | inl h => exact Bool.false_ne_true h.2.symm
  | inr h => exact Bool.false_ne_true (h rfl)

end NyeStack.Transfer
