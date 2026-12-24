/-!
Clear a common positive denominator before checking a square [0,s]^2.
All feasible centers have nonnegative coordinates. A negative center
must be rejected before conversion to natural numbers. Contacts are legal.

The geometric interpretation is parametric in an ambient space. Its
points need not lie on the grid. It requires the open ball triangle
law, coordinate displacement bounds and the distance comparison for
the embedded centers. No completeness, optimization or rigidity claim.
-/
namespace NyeStack.DiskPack
set_option genInjectivity false

abbrev Point := Nat × Nat
def gap (a b : Nat) := (a-b)+(b-a)
def sq (p q : Point) := (gap p.1 q.1)^2 + (gap p.2 q.2)^2

def walls (s r : Nat) (p : Point) :=
  decide (r ≤ p.1) && decide (p.1+r ≤ s) && decide (r ≤ p.2) && decide (p.2+r ≤ s)
def separate (r : Nat) (p q : Point) := decide ((r+r)^2 ≤ sq p q)
def check (s r : Nat) : List Point → Bool
  | [] => decide (0 < r)
  | p :: ps => walls s r p && ps.all (separate r p) && check s r ps

def coord (p : Point) (i : Bool) := if i then p.1 else p.2

structure Plane (X : Type) where
  mark : Point → X
  near : X → X → Nat → Prop
  closed : X → X → Nat → Prop
  atLeast : X → Bool → Nat → Prop
  atMost : X → Bool → Nat → Prop
  triangle : ∀ a b z r t, near a z r → near b z t → near a b (r+t)
  compare : ∀ a b r, near (mark a) (mark b) r ↔ sq a b < r^2
  lower : ∀ p z r i b, closed (mark p) z r → b+r ≤ coord p i → atLeast z i b
  upper : ∀ p z r i b, closed (mark p) z r → coord p i + r ≤ b → atMost z i b

variable {X : Type} (M : Plane X)

def inside (s : Nat) (z : X) := ∀ i, M.atLeast z i 0 ∧ M.atMost z i s

def disjoint (r : Nat) (p q : Point) :=
  ∀ z, M.near (M.mark p) z r → M.near (M.mark q) z r → False

def Packing (s r : Nat) (ps : List Point) :=
  0 < r ∧ (∀ p, p ∈ ps → ∀ z, M.closed (M.mark p) z r → inside M s z) ∧
    ps.Pairwise (disjoint M r)

theorem two {a b : Bool} (h : (a && b) = true) : a = true ∧ b = true := by
  cases a with
  | false => cases h
  | true =>
    cases b with
    | false => cases h
    | true => exact ⟨rfl,rfl⟩

theorem contain (p : Point) (s r : Nat) (h : walls s r p = true) (z : X)
    (d : M.closed (M.mark p) z r) : inside M s z := by
  obtain ⟨abc,e⟩ := two h
  obtain ⟨ab,c⟩ := two abc
  obtain ⟨a,b⟩ := two ab
  intro i
  constructor
  · apply M.lower _ _ _ _ _ d
    rw [Nat.zero_add]
    cases i with
    | true => exact of_decide_eq_true a
    | false => exact of_decide_eq_true c
  · apply M.upper _ _ _ _ _ d
    cases i with
    | true => exact of_decide_eq_true b
    | false => exact of_decide_eq_true e

theorem allPairs (r : Nat) (p : Point) (ps : List Point)
    (h : ps.all (separate r p) = true) : ∀ q, q ∈ ps → disjoint M r p q := by
  induction ps with
  | nil => intro _ m; cases m
  | cons q qs ih =>
    change (separate r p q && qs.all (separate r p)) = true at h
    obtain ⟨a,b⟩ := two h
    intro v m
    cases m with
    | head =>
      intro z hx hy
      have lower : (r+r)^2 ≤ sq p q := of_decide_eq_true a
      exact Nat.not_lt_of_le lower ((M.compare _ _ _).mp (M.triangle _ _ _ _ _ hx hy))
    | tail _ t => exact ih b v t

theorem sound (s r : Nat) (ps : List Point) (h : check s r ps = true) :
    Packing M s r ps := by
  induction ps with
  | nil => exact ⟨of_decide_eq_true h,(by intro p m; cases m),.nil⟩
  | cons p ps ih =>
    rw [check] at h
    obtain ⟨a,b⟩ := two h
    obtain ⟨w,g⟩ := two a
    obtain ⟨pos,room,pairs⟩ := ih b
    refine ⟨pos,?_,.cons (allPairs M _ _ _ g) pairs⟩
    intro q mem
    cases mem with
    | head => exact contain M _ _ _ w
    | tail _ m => exact room _ m

theorem rowChecked (r : Nat) (p : Point) (ps : List Point)
    (h : ps.all (separate r p) = true) : ∀ q, q ∈ ps → separate r p q = true := by
  induction ps with
  | nil => intro _ m; cases m
  | cons q qs ih =>
    change (separate r p q && qs.all (separate r p)) = true at h
    intro v m
    cases m with
    | head => exact (two h).1
    | tail _ t => exact ih (two h).2 v t

def unit := 1000000000000
def row (x : Nat) := [(unit,unit),(3*unit,unit),(unit,3*unit),(x,3*unit)]

theorem wallLoss :
    check (4*unit) unit (row (3*unit)) = true ∧
    check (4*unit) unit (row (3*unit-1)) = false ∧
    check (4*unit) unit (row (3*unit+1)) = false ∧
    (row (3*unit+1)).Pairwise (fun p q => separate unit p q = true) := by
  refine ⟨rfl,rfl,rfl,.cons ?_ (.cons ?_ (.cons ?_ (.cons ?_ .nil)))⟩
  all_goals apply rowChecked; rfl

end NyeStack.DiskPack
