import Transit
import Weighted
/-!
Cyclic additive quotients with explicit representative predicates.
Equality of classes means agreement on membership at every argument.
No representative is selected by choice.
-/
namespace NyeStack.CyclicMap
set_option genInjectivity false

def Rel (n x y : Nat) := ∃ i j, x+n*i=y+n*j

theorem same (n x : Nat) : Rel n x x := ⟨0,0,rfl⟩

theorem reverse {n x y : Nat} (h : Rel n x y) : Rel n y x := by
  obtain ⟨i,j,e⟩ := h
  exact ⟨j,i,e.symm⟩

theorem chain {n x y z : Nat} (h : Rel n x y) (k : Rel n y z) : Rel n x z := by
  obtain ⟨i,j,e⟩ := h
  obtain ⟨u,v,r⟩ := k
  refine ⟨i+u,v+j,?_⟩
  rw [Nat.mul_add,Nat.mul_add,← Nat.add_assoc,← Nat.add_assoc z,e,
      Nat.add_assoc,Nat.add_comm (n*j),← Nat.add_assoc,r]

theorem shift {n x y : Nat} (h : Rel n x y) (a : Nat) : Rel n (a+x) (a+y) := by
  obtain ⟨i,j,e⟩ := h
  refine ⟨i,j,?_⟩
  rw [Nat.add_assoc,e,Nat.add_assoc]

theorem plus {n x y u v : Nat} (h : Rel n x y) (k : Rel n u v) :
    Rel n (x+u) (y+v) := by
  refine chain ?_ (shift k y)
  rw [Nat.add_comm,Nat.add_comm y]
  exact shift h u

theorem origin (n x : Nat) (pos : 0 < n) :
    Rel n x 0 ↔ ∃ k, x=n*k := by
  constructor
  · rintro ⟨i,j,h⟩
    rw [Nat.zero_add] at h
    have u : n*i ≤ n*j := Nat.le_trans (Nat.le_add_left _ _) (Nat.le_of_eq h)
    obtain ⟨d,e⟩ := Nat.le.dest (Nat.le_of_mul_le_mul_left u pos)
    rw [← e,Nat.mul_add,Nat.add_comm (n*i)] at h
    exact ⟨d,Transit.cancel _ _ _ h⟩
  · rintro ⟨d,rfl⟩
    exact ⟨0,d,(Nat.zero_add _).symm⟩

def Descent (m n u : Nat) := ∀ x y, Rel m x y → Rel n (u*x) (u*y)

theorem criterion (m n u : Nat) (pos : 0 < n) :
    Descent m n u ↔ ∃ k, m*u=n*k := by
  constructor
  · intro f
    rw [Nat.mul_comm m]
    have h : Rel m m 0 := ⟨0,1,by rw [Nat.mul_one,Nat.zero_add]; rfl⟩
    exact (origin n _ pos).mp (f m 0 h)
  · rintro ⟨k,t⟩ x y ⟨i,j,e⟩
    refine ⟨k*i,k*j,?_⟩
    have h : u*(x+m*i)=u*(y+m*j) := congrArg (u*·) e
    rw [Nat.mul_add,Nat.mul_add,← Weighted.regroup u,← Weighted.regroup u,
        Nat.mul_comm u m,t,Weighted.regroup,Weighted.regroup] at h
    exact h

abbrev Class := Nat → Prop
def Equal (p q : Class) := ∀ z, p z ↔ q z
def maps (n u : Nat) (p : Class) : Class := fun y => ∃ x, p x ∧ Rel n (u*x) y
def add (n : Nat) (p q : Class) : Class := fun z => ∃ x y, p x ∧ q y ∧ Rel n (x+y) z

theorem represented {m n u : Nat} (h : Descent m n u) (x : Nat) :
    Equal (maps n u (Rel m x)) (Rel n (u*x)) := by
  intro z
  constructor
  · rintro ⟨y,e,r⟩
    exact chain (h _ _ e) r
  · exact fun a => ⟨x,same _ _,a⟩

theorem additive {m n u : Nat} (h : Descent m n u) (a b : Nat) :
    Equal (maps n u (add m (Rel m a) (Rel m b)))
      (add n (maps n u (Rel m a)) (maps n u (Rel m b))) := by
  intro z
  constructor
  · rintro ⟨v,⟨x,y,r,s,t⟩,k⟩
    have link := chain (h _ _ (chain (plus r s) t)) k
    rw [Nat.mul_add] at link
    exact ⟨u*a,u*b,(represented h a _).mpr (same _ _),
      (represented h b _).mpr (same _ _),link⟩
  · rintro ⟨x,y,r,s,t⟩
    have link := chain (plus ((represented h a x).mp r) ((represented h b y).mp s)) t
    rw [← Nat.mul_add] at link
    exact ⟨a+b,⟨a,b,same _ _,same _ _,same _ _⟩,link⟩

theorem three (a b : Nat) :
    Equal (maps 6 3 (add 4 (Rel 4 a) (Rel 4 b)))
      (add 6 (maps 6 3 (Rel 4 a)) (maps 6 3 (Rel 4 b))) :=
  additive ((criterion 4 6 3 (by decide)).mpr ⟨2,rfl⟩) a b

theorem wrong : ¬Descent 4 6 1 := by
  intro h
  obtain ⟨k,e⟩ := (criterion _ _ _ (by decide)).mp h
  cases k with
  | zero => exact (show 4 ≠ 0 by decide) e
  | succ k =>
    have a : 6 ≤ 6*(k+1) := Nat.le_add_left 6 (6*k)
    exact (show ¬6 ≤ 4 by decide) (Nat.le_trans a (Nat.le_of_eq e.symm))

end NyeStack.CyclicMap
