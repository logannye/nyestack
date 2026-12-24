/-!
Exact completion at any common integer scale. Each query may clear its own
rational denominators. The baseline table must realize the observations and
supply a path of its stated length between each pair of vertices.
-/
namespace NyeStack.DistanceCut
set_option genInjectivity false
variable {X : Type}
abbrev Table (X : Type) := X → X → Nat

structure Metric (d : Table X) : Prop where
  diagonal : ∀ v, d v v = 0
  positive : ∀ u v, u ≠ v → 0 < d u v
  flip : ∀ u v, d u v = d v u
  triangle : ∀ u v w, d u w ≤ d u v + d v w

def Fits (obs : X → X → Prop) (d m : Table X) :=
  ∀ u v, obs u v → m u v = d u v

inductive Path (obs : X → X → Prop) (d : Table X) : X → X → Nat → Prop
  | here (x) : Path obs d x x 0
  | step {u v w n} : obs u v → Path obs d v w n → Path obs d u w (d u v + n)

theorem cost {obs : X → X → Prop} {d m : Table X} (h : Metric m) (fit : Fits obs d m)
    {u v : X} {n} (p : Path obs d u v n) : m u v ≤ n := by
  induction p with
  | here v => rw [h.diagonal]; exact Nat.le_refl _
  | @step u v w n edge _ ih =>
    have a := h.triangle u v w
    rw [fit u v edge] at a
    exact Nat.le_trans a (Nat.add_le_add_left ih _)

def least (x y : Nat) := if x ≤ y then x else y

theorem lowLeft (x y : Nat) : least x y ≤ x := by
  unfold least
  split
  · exact Nat.le_refl _
  · rename_i e
    exact Nat.le_of_not_lt (fun h => e (Nat.le_of_lt h))

theorem lowRight (x y : Nat) : least x y ≤ y := by
  unfold least
  split
  · assumption
  · exact Nat.le_refl _

theorem choice (x y : Nat) : least x y = x ∨ least x y = y := by
  unfold least
  split
  · exact Or.inl rfl
  · exact Or.inr rfl

def via (d : Table X) (i j : X) (x : Nat) (u v : X) := d u i + (x + d j v)
def cut (d : Table X) (i j : X) (x : Nat) (u v : X) :=
  least (d u v) (least (via d i j x u v) (via d j i x u v))

variable (d : Table X) (i j : X) (x : Nat)
theorem direct (u v : X) : cut d i j x u v ≤ d u v := lowLeft _ _
theorem forward (u v : X) : cut d i j x u v ≤ via d i j x u v :=
  Nat.le_trans (lowRight _ _) (lowLeft _ _)
theorem reverse (u v : X) : cut d i j x u v ≤ via d j i x u v :=
  Nat.le_trans (lowRight _ _) (lowRight _ _)

theorem branches (u v : X) :
    cut d i j x u v = d u v ∨ cut d i j x u v = via d i j x u v ∨
    cut d i j x u v = via d j i x u v := by
  cases choice (d u v) (least (via d i j x u v) (via d j i x u v)) with
  | inl h => exact .inl h
  | inr h =>
    cases choice (via d i j x u v) (via d j i x u v) with
    | inl t => exact .inr (.inl (h.trans t))
    | inr t => exact .inr (.inr (h.trans t))

theorem floorVia (u v : X) : x ≤ via d i j x u v :=
  Nat.le_trans (Nat.le_add_right x (d j v)) (Nat.le_add_left _ _)

theorem floorCut (u v : X) (b : Nat) (p : b ≤ d u v)
    (q : b ≤ via d i j x u v) (r : b ≤ via d j i x u v) : b ≤ cut d i j x u v := by
  rcases branches d i j x u v with h | h | h
  · rw [h]; exact p
  · rw [h]; exact q
  · rw [h]; exact r

theorem reverseVia (h : Metric d) (u v : X) :
    via d i j x u v = via d j i x v u := by
  unfold via
  rw [h.flip u i,h.flip j v,Nat.add_comm (d i u),Nat.add_comm x,Nat.add_assoc,Nat.add_comm x]

theorem reversed (h : Metric d) (u v : X) :
    cut d i j x u v ≤ cut d i j x v u := by
  apply floorCut
  · rw [h.flip]; exact direct _ _ _ _ _ _
  · rw [reverseVia _ _ _ _ h]; exact reverse _ _ _ _ _ _
  · rw [reverseVia _ _ _ _ h]; exact forward _ _ _ _ _ _

theorem approach (h : Metric d) (u v w : X) :
    via d i j x u w ≤ d u v + via d i j x v w := by
  unfold via
  rw [← Nat.add_assoc (d u v)]
  exact Nat.add_le_add_right (h.triangle _ _ _) _

theorem firstLeg (h : Metric d) (u v w : X) :
    cut d i j x u w ≤ d u v + cut d i j x v w := by
  rcases branches d i j x v w with e | e | e
  · rw [e]
    exact Nat.le_trans (direct _ _ _ _ _ _) (h.triangle _ _ _)
  · rw [e]
    exact Nat.le_trans (forward _ _ _ _ _ _) (approach _ _ _ _ h _ _ _)
  · rw [e]
    exact Nat.le_trans (reverse _ _ _ _ _ _) (approach _ _ _ _ h _ _ _)

theorem lastLeg (h : Metric d) (u v w : X) :
    cut d i j x u w ≤ cut d i j x u v + d v w := by
  rw [Nat.add_comm,h.flip v w]
  exact Nat.le_trans (reversed _ _ _ _ h _ _) (Nat.le_trans (firstLeg _ _ _ _ h _ _ _)
    (Nat.add_le_add_left (reversed _ _ _ _ h _ _) _))

theorem repeated (u v w : X) :
    via d i j x u w ≤ via d i j x u v + via d i j x v w := by
  unfold via
  rw [Nat.add_assoc (d u i)]
  exact Nat.add_le_add_left (Nat.le_trans (Nat.le_add_left _ (d v i)) (Nat.le_add_left _ _)) _

theorem cancelled (h : Metric d) (u v w : X) :
    d u w ≤ via d i j x u v + via d j i x v w := by
  unfold via
  rw [Nat.add_assoc (d u i)]
  exact Nat.le_trans (h.triangle u i w) (Nat.add_le_add_left
    (Nat.le_trans (Nat.le_add_left _ x)
      (Nat.le_trans (Nat.le_add_left _ (d v j)) (Nat.le_add_left _ _))) _)

theorem triangle (h : Metric d) (u v w : X) :
    cut d i j x u w ≤ cut d i j x u v + cut d i j x v w := by
  rcases branches d i j x u v with a | a | a
  · rw [a]
    exact firstLeg _ _ _ _ h _ _ _
  · rcases branches d i j x v w with b | b | b
    · rw [b]; exact lastLeg _ _ _ _ h _ _ _
    · rw [a,b]; exact Nat.le_trans (forward _ _ _ _ _ _) (repeated _ _ _ _ _ _ _)
    · rw [a,b]; exact Nat.le_trans (direct _ _ _ _ _ _) (cancelled _ _ _ _ h _ _ _)
  · rcases branches d i j x v w with b | b | b
    · rw [b]; exact lastLeg _ _ _ _ h _ _ _
    · rw [a,b]; exact Nat.le_trans (direct _ _ _ _ _ _) (cancelled _ _ _ _ h _ _ _)
    · rw [a,b]; exact Nat.le_trans (reverse _ _ _ _ _ _) (repeated _ _ _ _ _ _ _)

theorem metric (h : Metric d) (pos : 0 < x) : Metric (cut d i j x) where
  diagonal v := Nat.le_antisymm (Nat.le_trans (direct _ _ _ _ _ _) (Nat.le_of_eq (h.diagonal v)))
    (Nat.zero_le _)
  positive u v ne := floorCut _ _ _ _ _ _ _ (h.positive u v ne)
    (Nat.le_trans pos (floorVia _ _ _ _ _ _)) (Nat.le_trans pos (floorVia _ _ _ _ _ _))
  flip u v := Nat.le_antisymm (reversed _ _ _ _ h u v) (reversed _ _ _ _ h v u)
  triangle := triangle _ _ _ _ h

def Admissible (obs : X → X → Prop) :=
  0 < x ∧ x ≤ d i j ∧ ∀ u v, obs u v →
    d u v ≤ via d i j x u v ∧ d u v ≤ via d j i x u v

theorem necessary {m : Table X} {obs : X → X → Prop}
    (h : Metric m) (fit : Fits obs d m) (upper : ∀ u v, m u v ≤ d u v)
    (eq : m i j = x) (u v : X) (uv : obs u v) : d u v ≤ via d i j x u v := by
  rw [← fit _ _ uv]
  have inner := h.triangle i j v
  rw [eq] at inner
  exact Nat.le_trans (h.triangle u i v) (Nat.add_le_add (upper _ _)
    (Nat.le_trans inner (Nat.add_le_add_left (upper _ _) _)))

theorem attain (obs : X → X → Prop) (h : Metric d) (ne : i ≠ j)
    (paths : ∀ u v, Path obs d u v (d u v)) :
    (∃ m, Metric m ∧ Fits obs d m ∧ m i j = x) ↔ Admissible d i j x obs := by
  constructor
  · rintro ⟨m,g,f,e⟩
    have all (u v : X) := cost g f (paths u v)
    have pos := g.positive i j ne
    have top := all i j
    rw [e] at pos top
    exact ⟨pos,top,fun u v uv =>
      ⟨necessary _ _ _ _ g f all e u v uv,necessary _ _ _ _ g f all ((g.flip j i).trans e) u v uv⟩⟩
  · rintro ⟨pos,upper,edges⟩
    refine ⟨cut d i j x,metric _ _ _ _ h pos,?_,?_⟩
    · intro u v uv
      exact Nat.le_antisymm (direct _ _ _ _ _ _)
        (floorCut _ _ _ _ _ _ _ (Nat.le_refl _) (edges u v uv).1 (edges u v uv).2)
    · apply Nat.le_antisymm
      · have p := forward d i j x i j
        unfold via at p
        rw [h.diagonal,h.diagonal,Nat.zero_add] at p
        exact p
      · exact floorCut _ _ _ _ _ _ _ upper (floorVia _ _ _ _ _ _) (floorVia _ _ _ _ _ _)

end NyeStack.DistanceCut
