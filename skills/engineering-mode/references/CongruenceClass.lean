import Lifts
/-! A receiver at the original modulus, including the incompatible case. -/
namespace NyeStack.CongruenceClass
set_option genInjectivity false
open Residue CommonFactor Lifts

def Classes (a b n g : Nat) :=
  ∃ m r, n = g*m ∧ r < m ∧ Indexing g m r (fun x => Same n (a*x) b)

theorem classify (a b n g : Nat) (p : 0 < n) (v : Greatest g a n) :
    (∃ x, Same n (a*x) b) ↔ Divides g b := by
  constructor
  · rintro ⟨x,z⟩
    exact necessary v.1 v.2.1 z
  · rintro ⟨j,rfl⟩
    obtain ⟨i,e⟩ := v.1
    obtain ⟨m,t⟩ := v.2.1
    have gp := (positive v.2.1 p).1
    have mp := (positive (a:=m) (m:=n) ⟨g,t.trans (Nat.mul_comm _ _)⟩ p).1
    rw [e,t] at v ⊢
    obtain ⟨r,_,z⟩ := enumerate j gp mp v
    exact ⟨r,(z.1 _ (z.2.1 0 gp)).mpr ⟨0,gp,rfl⟩⟩

theorem complete (a b n g : Nat) (p : 0 < n) (v : Greatest g a n) :
    Classes a b n g ↔ Divides g b := by
  have gp := (positive v.2.1 p).1
  constructor
  · rintro ⟨m,r,_,_,z⟩
    exact (classify a b n g p v).mp ⟨_,(z.1 _ (z.2.1 0 gp)).mpr ⟨0,gp,rfl⟩⟩
  · rintro ⟨j,rfl⟩
    obtain ⟨i,e⟩ := v.1
    obtain ⟨m,t⟩ := v.2.1
    have mp := (positive (a:=m) (m:=n) ⟨g,t.trans (Nat.mul_comm _ _)⟩ p).1
    rw [e,t] at v ⊢
    obtain ⟨r,h,z⟩ := enumerate j gp mp v
    exact ⟨m,r,rfl,h,z⟩

theorem total (a b n : Nat) (p : 0 < n) :
    ∃ g, 0 < g ∧ Greatest g a n ∧
      (Classes a b n g ↔ Divides g b) ∧ ((∃ x, Same n (a*x) b) ↔ Divides g b) := by
  obtain ⟨g,z,v⟩ := greatest a n (Nat.lt_of_lt_of_le p (Nat.le_add_left _ _))
  exact ⟨g,z,v,complete a b n g p v,classify a b n g p v⟩

end NyeStack.CongruenceClass
