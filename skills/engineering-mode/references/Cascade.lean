import FixedPoints
/-!
A row lists incoming nonnegative contributions. An occurrence contributes
at most once, regardless of the age of its source. The update is synchronous.
The predicate transformer admits finite evidence from below. On a Boolean
roster it computes exactly the progressive update.
-/
namespace NyeStack.Cascade
set_option genInjectivity false
open FixedPoints
variable {S : Type}

structure Network (S : Type) where
  seed : S → Bool
  threshold : S → Nat
  parents : S → List (S × Nat)

def weight (p : S → Bool) : List (S × Nat) → Nat
  | [] => 0
  | (x,w) :: rows => (if p x then w else 0) + weight p rows

def holds (p : S → Bool) : Region S := fun x => p x = true

theorem weightLe {p q : S → Bool} (h : Sub (holds p) (holds q)) (rows : List (S × Nat)) :
    weight p rows ≤ weight q rows := by
  induction rows with
  | nil => exact Nat.le_refl _
  | cons f rows ih =>
    obtain ⟨x,w⟩ := f
    rw [weight,weight]
    apply Nat.add_le_add _ ih
    cases e : p x with
    | false => exact Nat.zero_le _
    | true =>
      have v : q x = true := h x e
      rw [v]
      exact Nat.le_refl _

variable (g : Network S)
def test (p : S → Bool) (x : S) :=
  if p x then true else if g.threshold x ≤ weight p (g.parents x) then true else false

theorem testLaw (p : S → Bool) (x : S) :
    test g p x = true ↔ p x = true ∨ g.threshold x ≤ weight p (g.parents x) := by
  unfold test
  split
  · rename_i h
    exact ⟨fun _ => .inl h,fun _ => rfl⟩
  · rename_i h
    split
    · rename_i he
      exact ⟨fun _ => .inr he,fun _ => rfl⟩
    · rename_i he
      exact ⟨(fun a => nomatch a),fun a => False.elim (a.elim h he)⟩

def fire (active : Region S) : Region S := fun x =>
  g.seed x = true ∨ ∃ p, Sub (holds p) active ∧ test g p x = true

theorem monotone : Mono (fire g) := by
  intro p q h x a
  cases a with
  | inl t => exact .inl t
  | inr z =>
    obtain ⟨r,u,b⟩ := z
    exact .inr ⟨r,fun y i => h y (u y i),b⟩

theorem stepLaw (p : S → Bool) (s : Sub (holds g.seed) (holds p)) :
    Same (fire g (holds p)) (holds (test g p)) := by
  intro x
  constructor
  · intro a
    apply (testLaw g p x).mpr
    cases a with
    | inl b => exact .inl (s x b)
    | inr z =>
      obtain ⟨q,u,b⟩ := z
      cases (testLaw g q x).mp b with
      | inl k => exact .inl (u x k)
      | inr k => exact .inr (Nat.le_trans k (weightLe u _))
  · exact fun a => .inr ⟨p,fun _ i => i,a⟩

def round : Nat → S → Bool
  | 0 => g.seed
  | n+1 => test g (round n)

theorem marked (n : Nat) : Sub (holds g.seed) (holds (round g n)) := by
  induction n with
  | zero => exact fun _ a => a
  | succ n ih => exact fun x h => (testLaw _ _ _).mpr (.inl (ih x h))

theorem generated (n : Nat) : Sub (holds (round g n)) (lfp (fire g)) := by
  induction n with
  | zero => exact fun x a => leastClosed _ (monotone g) x (.inl a)
  | succ n ih => exact fun x a => leastClosed _ (monotone g) x (.inr ⟨_,ih,a⟩)

theorem exactRound (n : Nat) (done : ∀ x, round g (n+1) x = round g n x) :
    Same (holds (round g n)) (lfp (fire g)) := by
  intro x
  refine ⟨generated g n x,induct (fire g) (holds (round g n)) ?_ x⟩
  intro y h
  exact (done y).symm.trans ((stepLaw g _ (marked g n) y).mp h)

inductive Node where | seed | left | right | both | short
open Node

def fork : Network Node where
  seed x := match x with | seed => true | left | right | both | short => false
  threshold x := match x with | both => 3 | short => 2 | seed | left | right => 1
  parents x := match x with
    | seed => []
    | left | right => [(seed,1)]
    | both => [(left,2),(right,1)]
    | short => [(both,1)]

theorem closure : Same (holds (round fork 2)) (lfp (fire fork)) :=
  exactRound fork 2 (by intro x; cases x <;> rfl)

theorem waves :
    round fork 0 left = false ∧ round fork 1 left = true ∧
    round fork 1 right = true ∧ round fork 1 both = false ∧
    lfp (fire fork) both ∧ ¬lfp (fire fork) short :=
  ⟨rfl,rfl,rfl,rfl,(closure both).mp rfl,fun h => nomatch (closure short).mpr h⟩

def cycle : Network Bool := ⟨fun _ => false,fun _ => 1,fun x => [(!x,1)]⟩

theorem unseeded :
    (∀ x, test cycle (fun _ => true) x = true) ∧ ¬lfp (fire cycle) true :=
  ⟨fun _ => rfl,fun h => nomatch (exactRound cycle 0 (fun _ => rfl) true).mpr h⟩

end NyeStack.Cascade
