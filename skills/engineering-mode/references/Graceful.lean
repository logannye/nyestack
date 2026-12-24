/-!
Incremental step for a gracefully labelled finite tree. The old incidence
and every old edge difference are unchanged. The label of the new edge is
the difference to the new maximum vertex. Its incidence is fixed in advance.
-/
namespace NyeStack.Graceful
set_option genInjectivity false

variable {X Y : Type}

/-- Each label in the closed interval occurs exactly once and no others occur. -/
structure Exact (f : X → Nat) (lo n : Nat) : Prop where
  range : ∀ x, lo ≤ f x ∧ f x ≤ n
  unique : ∀ x y, f x = f y → x = y
  full : ∀ i, lo ≤ i → i ≤ n → ∃ x, f x = i

def extend (f : X → Nat) (i : Nat) : Option X → Nat
  | none => i
  | some x => f x

theorem grow {f : X → Nat} {a n : Nat} (h : Exact f a n) (p : a ≤ n+1) :
    Exact (extend f (n+1)) a (n+1) where
  range := by
    intro x
    cases x with
    | none => exact ⟨p,Nat.le_refl _⟩
    | some y => exact ⟨(h.range y).1,Nat.le.step (h.range y).2⟩
  unique := by
    intro x y e
    have fresh (z : X) (b : n+1 = f z) : False :=
      Nat.not_succ_le_self n (b.symm ▸ (h.range z).2 : n+1 ≤ n)
    cases x <;> cases y
    · rfl
    · exact False.elim (fresh _ e)
    · exact False.elim (fresh _ e.symm)
    · exact congrArg some (h.unique _ _ e)
  full := by
    intro i lower upper
    cases Nat.eq_or_lt_of_le upper with
    | inl e => exact ⟨none,e.symm⟩
    | inr lt =>
      obtain ⟨x,hx⟩ := h.full i lower (Nat.le_of_lt_succ lt)
      exact ⟨some x,hx⟩

theorem onlyNext {f : X → Nat} {a n d : Nat} (h : Exact f a n)
    (p : Exact (extend f d) a (n+1)) : d = n+1 := by
  cases Nat.eq_or_lt_of_le (p.range none).2 with
  | inl e => exact e
  | inr lt =>
    obtain ⟨x,hx⟩ := h.full d (p.range none).1 (Nat.le_of_lt_succ lt)
    cases p.unique (some x) none hx

theorem cancel (n x : Nat) (e : n + x = n) : x = 0 := by
  cases x with
  | zero => rfl
  | succ y =>
    have h := Nat.succ_le_succ (Nat.le_add_right n y)
    exact False.elim (Nat.not_succ_le_self n (Eq.mp (congrArg (fun k => n+1 ≤ k) e) h))

def Fits (f : X → Nat) (g : Y → Nat) (n d : Nat) :=
  Exact (extend f (n+1)) 0 (n+1) ∧ Exact (extend g d) 1 (n+1)

/-- The edge equation uses naturals, so there is no truncated subtraction. -/
theorem attach {n d : Nat} {f : X → Nat} {g : Y → Nat} (v : X)
    (vertices : Exact f 0 n) (edges : Exact g 1 n) (edge : d + f v = n+1) :
    Fits f g n d ↔ f v = 0 := by
  constructor
  · intro next
    have eq := onlyNext edges next.2
    rw [eq] at edge
    exact cancel (n+1) (f v) edge
  · intro zero
    rw [zero] at edge
    have eq : d = n+1 := edge
    rw [eq]
    exact ⟨grow vertices (Nat.zero_le _),grow edges (Nat.succ_pos _)⟩

def label : Bool → Nat
  | false => 0
  | true => 1

theorem pair : Exact label 0 1 where
  range := by intro a; cases a <;> decide
  unique := by intro a b; cases a <;> cases b <;> intro h <;> first | rfl | cases h
  full := by
    intro i _ hi
    cases i with
    | zero => exact ⟨false,rfl⟩
    | succ j =>
      have e := Nat.le_antisymm (Nat.le_of_succ_le_succ hi) (Nat.zero_le _)
      exact ⟨true,congrArg Nat.succ e.symm⟩

theorem single : Exact (fun _ : Unit => 1) 1 1 where
  range := fun _ => ⟨Nat.le_refl _,Nat.le_refl _⟩
  unique := fun _ _ _ => rfl
  full := fun _ lo hi => ⟨(),Nat.le_antisymm lo hi⟩

theorem attachFirst : Fits label (fun _ : Unit => 1) 1 2 :=
  (attach false pair single rfl).mpr rfl

theorem wrongEndpoint : ¬Fits label (fun _ : Unit => 1) 1 1 :=
  fun h => nomatch (attach true pair single rfl).mp h

theorem relabel : Exact (fun b => label (!b)) 0 1 := by
  refine ⟨fun b => pair.range (!b),?_,?_⟩
  · intro a b
    cases a <;> cases b <;> intro h <;> first | rfl | cases h
  · intro i l r
    obtain ⟨b,h⟩ := pair.full i l r
    exact ⟨!b,by cases b <;> exact h⟩

theorem changedQuestion :
    Fits (fun b => label (!b)) (fun _ : Unit => 1) 1 2 ∧
    ¬Fits label (fun _ : Unit => 1) 1 1 :=
  ⟨(attach true relabel single rfl).mpr rfl,wrongEndpoint⟩

end NyeStack.Graceful
