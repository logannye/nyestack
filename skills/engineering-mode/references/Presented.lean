import TwoExtension
/-!
Universal property for the two-generator presentation. This supplies
the link between the signed integer relation and the carry in the
normal form used to test whether the projection has a section.
-/
namespace NyeStack.Presented
set_option genInjectivity false
open TwoExtension
variable {X : Type} (g : Group X)

def times (x : X) : Nat → X
  | 0 => g.zero
  | n+1 => g.op x (times x n)

def scale (x : X) : Int → X
  | .ofNat n => times g x n
  | .negSucc n => g.neg (times g x (n+1))

def part (x : X) (d : Bool) := if d then x else g.zero
def eval (e f : X) (p : Rep) := g.op (part g e p.1) (part g f p.2)
def Rel (a : Int) (e f : X) :=
  g.op e e = g.zero ∧ g.op (scale g e a) (g.op f f) = g.zero

theorem right (x : X) : g.op x g.zero = x := (g.comm _ _).trans (g.unit _)

theorem cancel (x y z : X) (h : g.op x y = g.op x z) : y = z := by
  have s := congrArg (g.op (g.neg x)) h
  rw [← g.assoc,← g.assoc,g.inv,g.unit,g.unit] at s
  exact s

theorem mult (e : X) (h : g.op e e = g.zero) (n : Nat) :
    times g e n = part g e (odd n) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change g.op e (times g e n) = part g e (!(odd n))
    rw [ih]
    cases odd n with
    | false => exact right _ _
    | true => exact h

theorem signed (a : Int) (e : X) (h : g.op e e = g.zero) :
    scale g e a = part g e (twist a) := by
  cases a with
  | ofNat n => exact mult _ _ h _
  | negSucc n =>
    change g.neg (times g e (n+1)) = part g e (odd (n+1))
    rw [mult _ _ h]
    apply cancel g (part g e (odd (n+1)))
    rw [g.comm _ (g.neg _),g.inv]
    cases odd (n+1) with
    | true => exact h.symm
    | false => exact (g.unit _).symm

theorem carry (a : Int) (e f : X) (h : g.op e e = g.zero) :
    Rel g a e f ↔ g.op f f = part g e (twist a) := by
  have z : g.op (part g e (twist a)) (part g e (twist a)) = g.zero := by
    cases twist a with
    | true => exact h
    | false => exact g.unit _
  unfold Rel
  rw [signed g _ _ h]
  constructor
  · intro r; exact cancel _ _ _ _ (r.2.trans z.symm)
  · intro r; exact ⟨h,(congrArg (g.op _) r).trans z⟩

theorem realized (a : Int) : Rel (group (twist a)) a E F := by
  have h : add (twist a) E E = O := by cases twist a <;> rfl
  apply (carry _ _ _ _ h).mpr
  cases twist a <;> rfl

theorem regroup (x y z w : X) :
    g.op (g.op x y) (g.op z w) = g.op (g.op x z) (g.op y w) := by
  rw [g.assoc,← g.assoc y,g.comm y z,g.assoc z,g.assoc]

theorem first (e : X) (h : g.op e e = g.zero) (x y : Bool) :
    g.op (part g e x) (part g e y) = part g e (Bool.xor x y) := by
  cases x <;> cases y <;> first | exact g.unit _ | exact right _ _ | exact h

theorem second (e f : X) (t : Bool) (h : g.op f f = part g e t) (x y : Bool) :
    g.op (part g f x) (part g f y) =
      g.op (part g e (t && x && y)) (part g f (Bool.xor x y)) := by
  cases x <;> cases y <;> cases t
  all_goals first | rfl | exact (right _ f).trans (g.unit f).symm |
    exact h.trans (right _ _).symm

def Maps (a : Int) (e f : X) (m : Rep → X) :=
  m O = g.zero ∧ m E = e ∧ m F = f ∧
    ∀ x y, m (add (twist a) x y) = g.op (m x) (m y)

theorem factors (a : Int) (e f : X) (r : Rel g a e f) :
    Maps g a e f (eval g e f) := by
  refine ⟨g.unit _,right _ _,g.unit _,?_⟩
  intro x y
  unfold eval
  rw [regroup g (part _ e x.1),first _ _ r.1,
    second _ _ _ _ ((carry g a e f r.1).mp r),← g.assoc,first _ _ r.1]
  rfl

theorem universal (a : Int) (e f : X) (r : Rel g a e f) :
    Maps g a e f (eval g e f) ∧
    ∀ m, Maps g a e f m → ∀ p, m p = eval g e f p := by
  have u := factors g a e f r
  refine ⟨u,?_⟩
  intro m h p
  have z := h.1.trans u.1.symm
  have he := h.2.1.trans u.2.1.symm
  have hf := h.2.2.1.trans u.2.2.1.symm
  obtain ⟨x,y⟩ := p
  cases x <;> cases y
  · exact z
  · exact hf
  · exact he
  · have eq : (true,true) = add (twist a) E F := by cases twist a <;> rfl
    rw [eq,h.2.2.2,u.2.2.2,he,hf]

theorem classification (a : Int) :
    Rel (group (twist a)) a E F ∧
    (∀ (Y : Type) (b : Group Y) (e f : Y), Rel b a e f →
      Maps b a e f (eval b e f) ∧ ∀ m, Maps b a e f m → ∀ p, m p = eval b e f p) ∧
    ((∃ s, Section (twist a) s) ↔ Even a) :=
  ⟨realized a, fun _ b e f => universal b a e f,splits a⟩

end NyeStack.Presented
