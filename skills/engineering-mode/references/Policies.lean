/-! Deterministic policies on information sets. The game tree has finite height
and a binary opponent. A missing legal move is a loss for the policy. -/
namespace NyeStack.Policies
set_option genInjectivity false

inductive Tree (V : Type) where
  | leaf (win : Bool)
  | ask (view : V) (legal : Bool → Bool) (no yes : Tree V)
  | opponent (no yes : Tree V)

variable {V : Type} (play : V → Bool)
open Tree

def check : Tree V → Bool
  | .leaf b => b
  | .ask i ok l r =>
    match play i with
    | true => ok true && check r
    | false => ok false && check l
  | .opponent l r => check l && check r

/-- A reachable losing history records the chosen action at each node.
An illegal decision ends the history immediately. -/
inductive Failure : Tree V → List Bool → Prop
  | lose : Failure (.leaf false) []
  | illegal {i ok l r} : ok (play i) = false → Failure (.ask i ok l r) [play i]
  | left {i ok l r w} : play i = false → ok false = true →
      Failure l w → Failure (.ask i ok l r) (false :: w)
  | right {i ok l r w} : play i = true → ok true = true →
      Failure r w → Failure (.ask i ok l r) (true :: w)
  | first {l r w} : Failure l w → Failure (.opponent l r) (false :: w)
  | second {l r w} : Failure r w → Failure (.opponent l r) (true :: w)

theorem refute (t : Tree V) (w : List Bool) (p : Failure play t w) :
    check play t = false := by
  induction p with
  | lose => rfl
  | @illegal i ok l r h =>
    rw [check]
    cases e : play i <;> rw [e] at h <;> rw [h] <;> rfl
  | left e h _ ih => rw [check,e,h,ih]; rfl
  | right e h _ ih => rw [check,e,h,ih]; rfl
  | first _ ih => rw [check,ih]; rfl
  | @second l _ _ _ ih =>
    rw [check,ih]
    cases check play l <;> rfl

theorem witness (t : Tree V) (h : check play t = false) :
    ∃ w, Failure play t w := by
  induction t with
  | leaf x =>
    cases x with
    | false => exact ⟨[],.lose⟩
    | true => cases h
  | ask i ok l r left right =>
    rw [check] at h
    cases a : ok (play i) with
    | false => exact ⟨_,.illegal a⟩
    | true =>
      cases e : play i with
      | false =>
        rw [e] at a h
        rw [a] at h
        obtain ⟨w,k⟩ := left h
        exact ⟨_,.left e a k⟩
      | true =>
        rw [e] at a h
        rw [a] at h
        obtain ⟨w,k⟩ := right h
        exact ⟨_,.right e a k⟩
  | opponent l r left right =>
    rw [check] at h
    cases e : check play l with
    | false =>
      obtain ⟨w,k⟩ := left e
      exact ⟨_,.first k⟩
    | true =>
      rw [e] at h
      obtain ⟨w,k⟩ := right h
      exact ⟨_,.second k⟩

theorem exactTest (t : Tree V) : check play t = true ↔ ∀ w, ¬Failure play t w := by
  constructor
  · intro yes w p
    exact Bool.false_ne_true ((refute play t w p).symm.trans yes)
  · intro safe
    cases h : check play t with
    | true => rfl
    | false =>
      obtain ⟨w,p⟩ := witness play t h
      exact (safe w p).elim

def guess (i : V) (correct : Bool) := ask i (fun _ => true) (leaf (!correct)) (leaf correct)
def test (a b : V) := opponent (guess a false) (guess b true)

theorem visible (w : List Bool) : ¬Failure id (test false true) w :=
  (exactTest id _).mp rfl w

theorem hidden :
    (∀ b, ∃ p : Unit → Bool, check p (guess () b) = true) ∧
    ¬ ∃ p : Unit → Bool, check p (test () ()) = true := by
  refine ⟨fun b => ⟨fun _ => b,by cases b <;> rfl⟩,?_⟩
  rintro ⟨p,h⟩
  change ((match p () with | true => false | false => true) &&
    (match p () with | true => true | false => false)) = true at h
  cases e : p () <;> rw [e] at h <;> cases h

theorem blocked : Failure (fun _ : Unit => true)
    (.ask () (fun _ => false) (.leaf true) (.leaf true)) [true] :=
  .illegal rfl

end NyeStack.Policies
