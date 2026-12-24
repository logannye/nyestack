/-!
Use local disjointness of simple arcs. The interval, open sets and
realization charts are explicit inputs. A homeomorphism may send an
ordinary vertex to the interior of an edge. Only the exceptional
valences can be read back without a chosen subdivision.
-/
namespace NyeStack.LocalArms
set_option genInjectivity false

abbrev Opens (X : Type) := (X → Prop) → Prop
variable {I X Y : Type}
def Continuous (a : Opens X) (b : Opens Y) (f : X → Y) :=
  ∀ S, b S → a (fun x => S (f x))

structure Homeo (a : Opens X) (b : Opens Y) where
  toFun : X → Y
  back : Y → X
  left : ∀ x, back (toFun x) = x
  right : ∀ y, toFun (back y) = y
  forward : Continuous a b toFun
  reverse : Continuous b a back

variable {a : Opens X} {b : Opens Y}
def inverse (h : Homeo a b) : Homeo b a :=
  ⟨h.back,h.toFun,h.right,h.left,h.reverse,h.forward⟩

theorem inj (h : Homeo a b) (x y : X) (p : h.toFun x = h.toFun y) : x = y :=
  (h.left _).symm.trans ((congrArg h.back p).trans (h.left _))

structure Interval (I : Type) where
  start : I
  opens : Opens I

variable (t : Interval I)

def Arc (a : Opens X) (x : X) (p : I → X) :=
  p t.start = x ∧ Continuous t.opens a p ∧ ∀ i j, p i = p j → i = j

def Apart (a : Opens X) (x : X) (p q : I → X) :=
  ∃ U, a U ∧ U x ∧ ∀ i j, U (p i) → p i = q j → p i = x

def Fan (a : Opens X) (x : X) (n : Nat) :=
  ∃ f : Nat → I → X, (∀ i, i < n → Arc t a x (f i)) ∧
    ∀ i j, i < n → j < n → i ≠ j → Apart a x (f i) (f j)

def Valence (a : Opens X) (x : X) (d : Nat) :=
  Fan t a x d ∧ ∀ m, Fan t a x m → m ≤ d

theorem move (h : Homeo a b) (x : X) (m : Nat) (f : Fan t a x m) : Fan t b (h.toFun x) m := by
  obtain ⟨arms,g,sep⟩ := f
  refine ⟨fun i s => h.toFun (arms i s),?_,?_⟩
  · intro i small
    obtain ⟨start,c,one⟩ := g i small
    exact ⟨congrArg _ start,fun S u => c _ (h.forward S u),
      fun u v p => one u v (inj h _ _ p)⟩
  · intro i j pi pj ne
    obtain ⟨U,o,atX,z⟩ := sep i j pi pj ne
    refine ⟨fun y => U (h.back y),h.reverse _ o,?_,?_⟩
    · change U (h.back (h.toFun x))
      rw [h.left]
      exact atX
    · intro u v inside eq
      change U (h.back (h.toFun (arms i u))) at inside
      rw [h.left] at inside
      exact congrArg h.toFun (z u v inside (inj h _ _ eq))

theorem intrinsic (h : Homeo a b) (x : X) (d : Nat) (v : Valence t a x d) :
    Valence t b (h.toFun x) d := by
  refine ⟨move t h _ _ v.1,?_⟩
  intro m f
  have other : Fan t a (h.back (h.toFun x)) m := move t (inverse h) _ _ f
  rw [h.left] at other
  exact v.2 _ other

theorem unique (x : X) (d e : Nat) (v : Valence t a x d) (w : Valence t a x e) : d = e :=
  Nat.le_antisymm (w.2 _ v.1) (v.2 _ w.1)

structure Graph where
  size : Nat
  degree : Nat → Nat

/-- Local charts must identify the maximum disjoint fan at each
    vertex and cover every other point by a two-arm chart. -/
structure Charts (a : Opens X) (g : Graph) where
  vertex : Nat → X
  index : X → Nat
  names : ∀ i j, i < g.size → j < g.size → vertex i = vertex j → i = j
  localFan : ∀ i, i < g.size → Valence t a (vertex i) (g.degree i)
  cover : ∀ x, Valence t a x 2 ∨ (index x < g.size ∧ vertex (index x) = x)

def AtLeast (g : Graph) (d m : Nat) :=
  ∃ f : Nat → Nat, (∀ i, i < m → f i < g.size ∧ g.degree (f i) = d) ∧
    ∀ i j, i < m → j < m → f i = f j → i = j

variable {g k : Graph}

theorem transfer (A : Charts t a g) (B : Charts t b k) (h : Homeo a b)
    (d m : Nat) (ne : d ≠ 2) (many : AtLeast g d m) : AtLeast k d m := by
  obtain ⟨f,v,one⟩ := many
  let y := fun i => h.toFun (A.vertex (f i))
  have locate (i : Nat) (s : i < m) :
      B.index (y i) < k.size ∧ B.vertex (B.index (y i)) = y i ∧
      k.degree (B.index (y i)) = d := by
    have c : Valence t b (y i) (g.degree (f i)) :=
      intrinsic t h _ _ (A.localFan _ (v i s).1)
    rw [(v i s).2] at c
    cases B.cover (y i) with
    | inl u => exact False.elim (ne (unique t _ _ _ c u))
    | inr w =>
      have q := B.localFan _ w.1
      rw [w.2] at q
      exact ⟨w.1,w.2,unique t _ _ _ q c⟩
  refine ⟨fun i => B.index (y i),fun i s => ⟨(locate i s).1,(locate i s).2.2⟩,?_⟩
  intro i j p q eq
  have same := (locate i p).2.1.symm.trans
    ((congrArg B.vertex eq).trans (locate j q).2.1)
  exact one _ _ p q (A.names _ _ (v i p).1 (v j q).1 (inj h _ _ same))

theorem invariant (A : Charts t a g) (B : Charts t b k) (h : Homeo a b)
    (d m : Nat) (ne : d ≠ 2) : AtLeast g d m ↔ AtLeast k d m :=
  ⟨transfer t A B h d m ne,transfer t B A (inverse h) d m ne⟩

def bow : Graph := ⟨5,fun i => if i = 0 then 4 else 2⟩
def theta : Graph := ⟨5,fun i => if i < 2 then 3 else 2⟩

theorem differs : AtLeast bow 4 1 ∧ ¬AtLeast theta 4 1 := by
  constructor
  · refine ⟨fun _ => 0,fun _ _ => ⟨(by decide : 0 < 5),rfl⟩,?_⟩
    intro i j p q _
    have only (n : Nat) (h : n < 1) : n = 0 := by
      cases n with
      | zero => rfl
      | succ n => exact False.elim (Nat.not_lt_of_le (Nat.succ_le_succ (Nat.zero_le n)) h)
    exact (only _ p).trans (only _ q).symm
  · rintro ⟨f,v,_⟩
    have w := (v 0 (by decide)).2
    change (if f 0 < 2 then 3 else 2) = 4 at w
    have bad (i : Nat) : (if i < 2 then 3 else 2) ≠ 4 := by
      split
      · exact (by decide : (3:Nat) ≠ 4)
      · exact (by decide : (2:Nat) ≠ 4)
    exact bad (f 0) w

theorem obstruction (A : Charts t a bow) (B : Charts t b theta) : Homeo a b → False :=
  fun h => differs.2 ((invariant t A B h 4 1 (by decide)).mp differs.1)

end NyeStack.LocalArms
