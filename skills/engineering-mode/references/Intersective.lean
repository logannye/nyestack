import SignedProduct
/-!
Every positive modulus admits a root of (x²−13)(x²−17)(x²−221).
Different prime powers may use different factors. No rational input
of either sign is a root. Neither direction follows from a finite
search over moduli or a test of finitely many fractions.
-/
namespace NyeStack.Intersective
set_option genInjectivity false
open Weighted Residue CommonFactor PrimeParts SquareCover LiftSquare SignedProduct
variable {p a m x : Nat}

def Has (m : Nat) := ∃ x, Vanish m (polynomial x 1)
def Choice (p a : Nat) := UnitAt a p ∧ Root p a

theorem fromSmall (u : UnitAt x p) (h : Same p (x*x) a) : Choice p a := by
  obtain ⟨t,z⟩ := unitProduct u u
  exact ⟨⟨t,chain (scale t (flip h)) z⟩,⟨x,h⟩⟩

theorem select (hp : Prime p) (g : 2 < p) : Choice p 13 ∨ Choice p 17 ∨ Choice p 221 := by
  have twoUnit := smallUnit hp (by decide) g
  cases either 13 p (pos hp) with
  | inl t =>
    have z : Same 13 (2*2) 17 := ⟨1,0,rfl⟩
    exact .inr (.inl (fromSmall twoUnit (restrict t z)))
  | inr s =>
    cases either 17 p (pos hp) with
    | inl t =>
      have z : Same 17 (8*8) 13 := ⟨0,3,rfl⟩
      exact .inl (fromSmall (unitProduct (unitProduct twoUnit twoUnit) twoUnit) (restrict t z))
    | inr t =>
      have u := invert hp s
      have v := invert hp t
      rcases cover hp g u 17 with h|h|h
      · exact .inl ⟨u,h⟩
      · exact .inr (.inl ⟨v,h⟩)
      · exact .inr (.inr ⟨unitProduct u v,h⟩)

theorem localPower (hp : Prime p) (k : Nat) : Has (p^(k+1)) := by
  have roots : Root (p^(k+1)) 13 ∨ Root (p^(k+1)) 17 ∨ Root (p^(k+1)) 221 := by
    cases Nat.eq_or_lt_of_le (show 2 ≤ p from hp.1) with
    | inl e =>
      rw [← e]
      exact .inr (.inl (evenLift _))
    | inr h =>
      rcases select hp h with ⟨u,r⟩|⟨u,r⟩|⟨u,r⟩
      · exact .inl (oddLift hp h u r k)
      · exact .inr (.inl (oddLift hp h u r k))
      · exact .inr (.inr (oddLift hp h u r k))
  rcases roots with ⟨x,h⟩|⟨x,h⟩|⟨x,h⟩
  · exact ⟨x,first (first h)⟩
  · exact ⟨x,first (second h)⟩
  · exact ⟨x,second h⟩

theorem join (u : UnitAt a m) (l : Has a) (r : Has m) : Has (a*m) := by
  obtain ⟨x,s⟩ := l
  obtain ⟨y,t⟩ := r
  obtain ⟨z,v,w⟩ := combine u x y
  exact ⟨z,glue u (transport v 1 s) (transport w 1 t)⟩

theorem all (n : Nat) : 0 < n → Has n := by
  apply inductionUp (fun k => 0 < k → Has k)
  intro k ih h
  cases Nat.eq_or_lt_of_le (show 1 ≤ k from h) with
  | inl e =>
    rw [← e]
    have z : Same 1 (1*1) 13 := ⟨12,0,rfl⟩
    exact ⟨1,first (first z)⟩
  | inr v =>
    obtain ⟨p,l,r,hp,e,g,w,u⟩ := decompose k v
    rw [e]
    exact join u (localPower hp l) (ih r w g)

theorem separation :
    (∀ m, 0 < m → Has m) ∧ (∀ x q, 0 < q → ¬ Zero (polynomial x q)) :=
  ⟨all,SignedProduct.global⟩

theorem refutation :
    ¬((∀ m, 0 < m → Has m) → ∃ x q, 0 < q ∧ Zero (polynomial x q)) := by
  intro h
  obtain ⟨x,q,p,e⟩ := h separation.1
  exact separation.2 x q p e

theorem mixed :
    Vanish 15 (polynomial 1 1) ∧ ¬ Vanish 15 (quad 1 1 13) ∧
    ¬ Vanish 15 (quad 1 1 17) ∧ ¬ Vanish 15 (quad 1 1 221) := by
  have h : Same 3 (1*1) 13 := ⟨4,0,rfl⟩
  have k : Same 5 (1*1) 221 := ⟨44,0,rfl⟩
  have l : Vanish 3 (polynomial 1 1) := first (first h)
  have r : Vanish 5 (polynomial 1 1) := second k
  have diff : ∀ b j a, b < 15 → 1 ≠ b → a = b+15*j → ¬Vanish 15 (quad 1 1 a) := by
    intro b j a z d e s
    change Same 15 1 (a*(1*1)) at s
    rw [Nat.mul_one,e] at s
    exact d (unique (by decide : 1 < 15) z (chain s (drop 15 b j)))
  exact ⟨glue (by exact ⟨2,0,1,rfl⟩ : UnitAt 3 5) l r,
    diff 13 0 _ (by decide) (by decide) rfl,diff 2 1 _ (by decide) (by decide) rfl,
    diff 11 14 _ (by decide) (by decide) rfl⟩

end NyeStack.Intersective
