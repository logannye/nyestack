import FixedPoints

/-! The controller observes the current state and chooses an enabled action.
The opponent can take any of its successors. A stopped game loses at
the next tick. No totality, choice or finite-horizon cutoff is assumed. -/
namespace NyeStack.SafetyGame
open FixedPoints
set_option genInjectivity false
variable {S A : Type}

structure Game (S A : Type) where
  safe : S → Prop
  move : S → A → S → Prop

variable (g : Game S A)

def enabled (s : S) (a : A) := ∃ t, g.move s a t

def predecessor (p : Region S) (s : S) :=
  g.safe s ∧ ∃ a, enabled g s a ∧ ∀ t, g.move s a t → p t

def wins := gfp (predecessor g)

theorem monotone : Mono (predecessor g) := by
  rintro p q sub s ⟨ok,a,on,all⟩
  exact ⟨ok,a,on,fun t h => sub t (all t h)⟩

theorem resolve (s : S) : wins g s ↔ predecessor g (wins g) s :=
  greatestFixed _ (monotone g) s

/-- A fixed selector keeps the supplied region. A losing rank requires
an actual opposing edge for each enabled action at a safe outside state. -/
def Keeps (p : S → Bool) (pick : S → A) :=
  ∀ s, p s = true → g.safe s ∧ enabled g s (pick s) ∧
    ∀ t, g.move s (pick s) t → p t = true

def Descent (p : S → Bool) (rank : S → Nat) :=
  ∀ s, p s = false → g.safe s → ∀ a, enabled g s a →
    ∃ t, g.move s a t ∧ p t = false ∧ rank t < rank s

theorem maximal (p : S → Bool) (rank : S → Nat) (d : Descent g p rank)
    (n : Nat) (s : S) (below : rank s ≤ n) (w : wins g s) : p s = true := by
  induction n generalizing s with
  | zero =>
    cases e : p s with
    | true => rfl
    | false =>
      obtain ⟨h,a,on,_⟩ := (resolve g s).mp w
      obtain ⟨t,_,_,lt⟩ := d s e h a on
      exact False.elim (Nat.not_lt_zero _ (Nat.lt_of_lt_of_le lt below))
  | succ n ih =>
    cases e : p s with
    | true => rfl
    | false =>
      obtain ⟨h,a,on,next⟩ := (resolve g s).mp w
      obtain ⟨t,edge,out,lt⟩ := d s e h a on
      have forced := ih t (Nat.le_of_lt_succ (Nat.lt_of_lt_of_le lt below)) (next t edge)
      exact Bool.noConfusion (out.symm.trans forced)

theorem certify (p : S → Bool) (pick : S → A) (rank : S → Nat)
    (k : Keeps g p pick) (d : Descent g p rank) (s : S) : p s = true ↔ wins g s := by
  constructor
  · apply coinduct (predecessor g) (fun x => p x = true) _ s
    intro t yes
    obtain ⟨ok,on,all⟩ := k t yes
    exact ⟨ok,pick t,on,all⟩
  · exact maximal g p rank d (rank s) s (Nat.le_refl _)

theorem greatest (p : S → Bool) (rank : S → Nat) (d : Descent g p rank)
    (q : Region S) (h : Sub q (predecessor g q)) : Sub q (fun x => p x = true) :=
  fun s m => maximal g p rank d _ s (Nat.le_refl _) (coinduct _ q h s m)

def stopped : Game Unit Unit := ⟨fun _ => True,fun _ _ _ => False⟩

theorem deadEnd :
    (∀ t, stopped.move () () t → stopped.safe t) ∧ ¬wins stopped () := by
  refine ⟨(fun _ _ => trivial),?_⟩
  intro h
  obtain ⟨_,_,⟨_,edge⟩,_⟩ := (resolve _ _).mp h
  exact edge

end NyeStack.SafetyGame
