import Std

namespace Square

theorem shortcut_fails : 27 % 10 = 7 ∧ (27 * 27) % 24 ≠ 1 := by decide

theorem square_one_iff (n : Nat) :
    (n * n) % 24 = 1 ↔ n % 2 = 1 ∧ n % 3 ≠ 0 := by
  have residues : ∀ r : Fin 24, (r.val * r.val) % 24 = 1 ↔
      r.val % 2 = 1 ∧ r.val % 3 ≠ 0 := by decide
  have h := residues ⟨n % 24, Nat.mod_lt n (by decide)⟩
  change ((n % 24) * (n % 24)) % 24 = 1 ↔
    (n % 24) % 2 = 1 ∧ (n % 24) % 3 ≠ 0 at h
  rw [Nat.mul_mod n n 24]
  rw [Nat.mod_mod_of_dvd n (by decide : 2 ∣ 24), Nat.mod_mod_of_dvd n (by decide : 3 ∣ 24)] at h
  exact h

end Square
#print axioms Square.shortcut_fails
#print axioms Square.square_one_iff
