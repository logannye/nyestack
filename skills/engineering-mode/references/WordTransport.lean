/-!
Indexed words may change the state sort. Every source letter expands to a
well-typed target word. Readout and error guarantees are separate from the
simulation, and are always stated in the receiver's units and direction.
-/
namespace NyeStack.WordTransport
set_option genInjectivity false

structure Machine where
  SortId : Type
  State : SortId → Type
  Label : SortId → SortId → Type
  step : ∀ {s t}, Label s t → State s → State t

inductive Word (M : Machine) : M.SortId → M.SortId → Type where
  | nil {s} : Word M s s
  | more {s r t} (e : M.Label s r) (rest : Word M r t) : Word M s t

variable {M N P : Machine} {i j k : M.SortId}

def run : {i j : M.SortId} → Word M i j → M.State i → M.State j
  | _, _, .nil, x => x
  | _, _, .more e w, x => run w (M.step e x)

def append : {i j : M.SortId} → Word M i j → Word M j k → Word M i k
  | _, _, .nil, v => v
  | _, _, .more e w, v => .more e (append w v)

theorem sequence (u : Word M i j) (v : Word M j k) (x : M.State i) :
    run (append u v) x = run v (run u x) := by
  induction u with
  | nil => rfl
  | more e _ ih => exact ih v (M.step e x)

structure Route (M N : Machine) where
  atSort : M.SortId → N.SortId
  carry : ∀ s, M.State s → N.State (atSort s)
  emit : ∀ {s t}, M.Label s t → Word N (atSort s) (atSort t)
  law : ∀ {s t} (e : M.Label s t) x, run (emit e) (carry s x) = carry t (M.step e x)

def compile (a : Route M N) : {i j : M.SortId} → Word M i j → Word N (a.atSort i) (a.atSort j)
  | _, _, .nil => .nil
  | _, _, .more e w => append (a.emit e) (compile a w)

theorem commute (a : Route M N) (w : Word M i j) (x : M.State i) :
    run (compile a w) (a.carry i x) = a.carry j (run w x) := by
  induction w with
  | nil => rfl
  | more e w ih =>
    rw [compile,sequence,a.law]
    exact ih (M.step e x)

def chain (a : Route M N) (b : Route N P) : Route M P where
  atSort s := b.atSort (a.atSort s)
  carry s x := b.carry _ (a.carry s x)
  emit e := compile b (a.emit e)
  law e x := (commute b (a.emit e) _).trans (congrArg (b.carry _) (a.law e x))

theorem twoWays (a : Route M N) (b : Route N P) (w : Word M i j) (x : M.State i) :
    run (compile (chain a b) w) ((chain a b).carry i x) =
    run (compile b (compile a w)) (b.carry _ (a.carry i x)) :=
  (commute (chain a b) w x).trans
    ((commute b (compile a w) _).trans (congrArg (b.carry _) (commute a w x))).symm

variable {U : Type} {u : U}

/-- Keep the unit in the type. Different units require an explicit conversion. -/
structure Reading (u : U) where
  value : Nat

def Lower (truth estimate : Reading u) (error : Nat) : Prop :=
  ∃ gap, truth.value = estimate.value + gap ∧ gap ≤ error

theorem sharp (x y : Reading u) : Lower x y 0 ↔ x.value = y.value := by
  constructor
  · rintro ⟨n,h,le⟩
    cases Nat.eq_zero_of_le_zero le
    exact h
  · exact fun h => ⟨0,h,Nat.le_refl _⟩

theorem budget {x y z : Reading u} {a b : Nat} (h : Lower x y a) (g : Lower y z b) :
    Lower x z (a + b) := by
  obtain ⟨i,hi,li⟩ := h
  obtain ⟨j,hj,lj⟩ := g
  refine ⟨i + j,?_,Nat.add_le_add li lj⟩
  exact hi.trans ((congrArg (· + i) hj).trans
    ((Nat.add_assoc _ _ _).trans (congrArg (z.value + ·) (Nat.add_comm _ _))))

theorem read (a : Route M N) (w : Word M i j) (x : M.State i)
    (truth : M.State j → Reading u) (decode : N.State (a.atSort j) → Reading u)
    (allowed : M.State j → Prop) (inside : allowed (run w x))
    (cap : Nat) (decoder : ∀ z, allowed z → Lower (truth z) (decode (a.carry j z)) cap) :
    Lower (truth (run w x)) (decode (run (compile a w) (a.carry i x))) cap := by
  rw [commute]
  exact decoder _ inside

/-- An operation can also incur a local discrepancy instead of commuting exactly.
The bound must be propagated through each step at the actual incoming error. -/
structure Approximation (M N : Machine) where
  atSort : M.SortId → N.SortId
  emit : ∀ {s t}, M.Label s t → Word N (atSort s) (atSort t)
  related : ∀ s, Nat → M.State s → N.State (atSort s) → Prop
  propagate : ∀ {s t}, M.Label s t → Nat → Nat
  law : ∀ {s t} (e : M.Label s t) n x y, related s n x y →
    related t (propagate e n) (M.step e x) (run (emit e) y)

def plan (a : Approximation M N) : {i j : M.SortId} → Word M i j → Word N (a.atSort i) (a.atSort j)
  | _, _, .nil => .nil
  | _, _, .more e w => append (a.emit e) (plan a w)

def cost (a : Approximation M N) : {i j : M.SortId} → Word M i j → Nat → Nat
  | _, _, .nil, n => n
  | _, _, .more e w, n => cost a w (a.propagate e n)

theorem finite (a : Approximation M N) (w : Word M i j) (n : Nat)
    (x : M.State i) (y : N.State (a.atSort i)) (h : a.related i n x y) :
    a.related j (cost a w n) (run w x) (run (plan a w) y) := by
  induction w generalizing n with
  | nil => exact h
  | more e w ih =>
    rw [plan,sequence]
    exact ih _ _ _ (a.law e n x y h)

theorem estimate (a : Approximation M N) (w : Word M i j) (n : Nat)
    (x : M.State i) (y : N.State (a.atSort i)) (h : a.related i n x y)
    (truth : M.State j → Reading u) (decode : N.State (a.atSort j) → Reading u)
    (law : ∀ b v z, a.related j b v z → Lower (truth v) (decode z) b)
    (limit : Nat) (enough : cost a w n ≤ limit) :
    Lower (truth (run w x)) (decode (run (plan a w) y)) limit := by
  obtain ⟨d,e,l⟩ := law _ _ _ (finite a w n x y h)
  exact ⟨d,e,Nat.le_trans l enough⟩

end NyeStack.WordTransport
