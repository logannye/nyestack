/-! A lane writes only if its exact address lies inside the output. -/
namespace NyeStack.VectorTail
set_option genInjectivity false

def address (width block lane : Nat) := width * block + lane
def Writes (count width block lane i : Nat) :=
  lane < width ∧ address width block lane = i ∧ i < count

def enabled (count width block lane : Nat) : Bool :=
  decide (lane < width ∧ address width block lane < count)

theorem guard (n w b j : Nat) :
    enabled n w b j = true ↔ Writes n w b j (address w b j) := by
  constructor
  · intro e
    obtain ⟨a,h⟩ := of_decide_eq_true e
    exact ⟨a,rfl,h⟩
  · intro h
    exact decide_eq_true (And.intro h.1 h.2.2)

theorem splitIndex (w i : Nat) (positive : 0 < w) : ∃ b j, j < w ∧ address w b j = i := by
  induction i with
  | zero => exact ⟨0,0,positive,rfl⟩
  | succ i ih =>
    obtain ⟨b,j,fit,h⟩ := ih
    cases Nat.lt_or_ge (j+1) w with
    | inl room => exact ⟨b,j+1,room,congrArg Nat.succ h⟩
    | inr past =>
      have last : w = j+1 := Nat.le_antisymm past fit
      refine ⟨b+1,0,positive,?_⟩
      change w * (b+1) = i+1
      rw [Nat.mul_succ]
      exact (congrArg (w*b + ·) last).trans (congrArg Nat.succ h)

theorem apart {w b j c k : Nat} (lt : b < c) (fit : j < w) :
    address w b j < address w c k := by
  have u : w*(b+1) ≤ w*c := Nat.mul_le_mul_left w lt
  rw [Nat.mul_succ] at u
  exact Nat.lt_of_lt_of_le (Nat.add_lt_add_left fit _) (Nat.le_trans u (Nat.le_add_right _ _))

theorem unique {n w b j c k i : Nat} (l : Writes n w b j i) (r : Writes n w c k i) :
    b = c ∧ j = k := by
  have eq := l.2.1.trans r.2.1.symm
  have same : b = c := Nat.le_antisymm
    (Nat.le_of_not_lt (fun lt => Nat.not_lt_of_ge (Nat.le_of_eq eq) (apart lt r.1)))
    (Nat.le_of_not_lt (fun lt => Nat.not_lt_of_ge (Nat.le_of_eq eq.symm) (apart lt l.1)))
  cases same
  exact ⟨rfl,Nat.le_antisymm
    (Nat.le_of_not_lt (fun lt => Nat.not_lt_of_ge (Nat.le_of_eq eq) (Nat.add_lt_add_left lt _)))
    (Nat.le_of_not_lt (fun lt => Nat.not_lt_of_ge (Nat.le_of_eq eq.symm) (Nat.add_lt_add_left lt _)))⟩

theorem once (n w i : Nat) (positive : 0 < w) :
    i < n ↔ ∃ b j, Writes n w b j i ∧
      ∀ c k, Writes n w c k i → b = c ∧ j = k := by
  constructor
  · intro valid
    obtain ⟨b,j,fit,e⟩ := splitIndex w i positive
    have h : Writes n w b j i := ⟨fit,e,valid⟩
    exact ⟨b,j,h,fun _ _ r => unique h r⟩
  · exact fun ⟨_,_,h,_⟩ => h.2.2

theorem finalBlock :
    enabled 5 4 1 0 = true ∧ enabled 5 4 1 1 = false ∧
    (1:Nat) < 4 ∧ address 4 1 1 = 5 :=
  ⟨rfl,rfl,by decide,rfl⟩

end NyeStack.VectorTail
