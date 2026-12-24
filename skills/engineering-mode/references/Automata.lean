/-! Positive words and optimal common resets for a total transition function. -/
namespace NyeStack.Automata
set_option genInjectivity false

variable {Q A : Type} (step : Q → A → Q)

def run (p : Q) : List A → Q
  | [] => p
  | a :: w => run (step p a) w

inductive Path {X : Type} (edge : X → X → Prop) : X → X → Prop
  | stop (x) : Path edge x x
  | more {x y z} : edge x y → Path edge y z → Path edge x z

variable (start : Q) (final : Q → Prop)

/-- The auxiliary source has no incoming edge. Its first edge consumes a letter. -/
def edge (x y : Option Q) := ∃ a, y = some (step (x.getD start) a)

theorem realizes (x : Q) (w : List A) :
    Path (edge step start) (some x) (some (run step x w)) := by
  induction w generalizing x with
  | nil => exact .stop _
  | cons a w ih => exact .more ⟨a,rfl⟩ (ih (step x a))

theorem extract {u v : Option Q} (p : Path (edge step start) u v) :
    ∀ y, v = some y → ∃ w, run step (u.getD start) w = y ∧ (u = none → w ≠ []) := by
  induction p with
  | stop x =>
    intro y e
    cases e
    exact ⟨[],rfl,fun h => nomatch h⟩
  | @more x z t a _ ih =>
    intro y e
    obtain ⟨c,rfl⟩ := a
    obtain ⟨w,b,_⟩ := ih y e
    exact ⟨c :: w,b,fun _ h => nomatch h⟩

def Positive :=
  ∃ w, w ≠ [] ∧ final (run step start w)

def Reaches :=
  ∃ y, Path (edge step start) none (some y) ∧ final y

theorem reduction : Positive step start final ↔ Reaches step start final := by
  constructor
  · rintro ⟨w,h,t⟩
    cases w with
    | nil => exact (h rfl).elim
    | cons a w => exact ⟨_,.more ⟨a,rfl⟩ (realizes step start (step start a) w),t⟩
  · rintro ⟨y,p,f⟩
    obtain ⟨w,h,ne⟩ := extract step start p _ rfl
    exact ⟨w,ne rfl,h.symm ▸ f⟩

def trap (_ _ : Bool) := true

theorem stuck (w : List Bool) : run trap true w = true := by
  induction w with
  | nil => rfl
  | cons a w ih => exact ih

theorem emptyOnly :
    Path (edge trap false) (some false) (some false) ∧
    ¬ Reaches trap false (fun b => b = false) := by
  refine ⟨.stop _,fun h => ?_⟩
  obtain ⟨w,hp,s⟩ := (reduction _ _ _).mpr h
  cases w with
  | nil => exact hp rfl
  | cons a w => exact Bool.false_ne_true (s.symm.trans (stuck w))

def Resets (w : List A) := ∀ x y, run step x w = run step y w
def Shortest (w : List A) := Resets step w ∧ ∀ v, v.length < w.length → ¬Resets step v

/-- A lower certificate evolves the entire state image under the same prefix.
A witness pair can be chosen separately for each reachable image. -/
structure Barrier (n : Nat) where
  layer : Nat → (Q → Q) → Prop
  initial : layer 0 id
  extend : ∀ i f, i + 1 < n → layer i f → ∀ a, layer (i+1) (fun q => step (f q) a)
  split : ∀ i f, i < n → layer i f → ∃ x y, f x ≠ f y

theorem follows {n : Nat} (b : Barrier step n) (i : Nat) (f : Q → Q) (p : b.layer i f)
    (v : List A) (h : i + v.length < n) :
    b.layer (i+v.length) (fun x => run step (f x) v) := by
  induction v generalizing i f with
  | nil => exact p
  | cons a v ih =>
    rw [List.length_cons, ← Nat.add_assoc, Nat.add_right_comm] at h ⊢
    exact ih (i+1) _ (b.extend _ _ (Nat.lt_of_le_of_lt (Nat.le_add_right _ _) h) p a) h

theorem optimum (w : List A) (ok : Resets step w) (b : Barrier step w.length) :
    Shortest step w := by
  refine ⟨ok,fun v h done => ?_⟩
  have hb : 0 + v.length < w.length := by rw [Nat.zero_add]; exact h
  obtain ⟨x,y,bad⟩ := b.split _ _ hb (follows step b 0 id b.initial v hb)
  exact bad (done x y)

inductive Point where | a | b | c
open Point

def merge : Point → Point → Point
  | a, a => a
  | a, b => b
  | a, c => b
  | b, a => b
  | b, b => a
  | b, c => b
  | c, a => b
  | c, b => b
  | c, c => a

theorem pairs (x y : Point) : ∃ t, merge x t = merge y t := by
  cases x <;> cases y <;> first | exact ⟨a,rfl⟩ | exact ⟨b,rfl⟩ | exact ⟨c,rfl⟩

theorem distinct : a ≠ b := fun h => nomatch h

def two : Barrier merge 2 where
  layer i f := (i = 0 ∧ f = id) ∨ (i = 1 ∧ ∃ t, f = fun q => merge q t)
  initial := .inl ⟨rfl,rfl⟩
  extend i f h p t := by
    rcases p with ⟨rfl,rfl⟩ | ⟨rfl,_⟩
    · exact .inr ⟨rfl,t,rfl⟩
    · exact (Nat.lt_irrefl 2 h).elim
  split i f _ p := by
    rcases p with ⟨_,rfl⟩ | ⟨_,t,rfl⟩
    · exact ⟨a,b,distinct⟩
    · cases t with
      | a => exact ⟨a,b,distinct⟩
      | b => exact ⟨b,a,distinct⟩
      | c => exact ⟨c,a,distinct⟩

theorem shortestExample : Shortest merge [a,c] :=
  optimum merge [a,c] (by intro x y; cases x <;> cases y <;> rfl) two

theorem separateBudgets :
    (∀ x y, ∃ t, merge x t = merge y t) ∧ ¬ ∃ t, Resets merge [t] :=
  ⟨pairs,fun ⟨t,h⟩ => shortestExample.2 [t] (show 1 < 2 by decide) h⟩

end NyeStack.Automata
