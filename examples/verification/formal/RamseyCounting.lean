import Ramsey33

/- The six vertices contribute at most 6 × 6 changes of color between
   incident edges. Without a monochromatic triangle each of the twenty
   triples contributes two such changes, giving 40 ≤ 36. Each term counts
   once per vertex of a triple. Only the upper triangle of the table is read. -/
namespace Counting

theorem upper : Forces 6 := by
  intro c
  let turn (a b : Bool) : Nat := if a = b then 0 else 1
  have vertex : ∀ a b d e f : Bool,
      turn a b + turn a d + turn a e + turn a f + turn b d + turn b e +
      turn b f + turn d e + turn d f + turn e f ≤ 6 := by decide
  have triple : ∀ x y z : Bool, ¬ (x = y ∧ y = z) →
      turn x y + turn x z + turn y z = 2 := by decide
  letI : Decidable (Triangle c) := by unfold Triangle; infer_instance
  by_cases h : Triangle c
  · exact h
  have v0 := vertex (c 0 1) (c 0 2) (c 0 3) (c 0 4) (c 0 5)
  have v1 := vertex (c 0 1) (c 1 2) (c 1 3) (c 1 4) (c 1 5)
  have v2 := vertex (c 0 2) (c 1 2) (c 2 3) (c 2 4) (c 2 5)
  have v3 := vertex (c 0 3) (c 1 3) (c 2 3) (c 3 4) (c 3 5)
  have v4 := vertex (c 0 4) (c 1 4) (c 2 4) (c 3 4) (c 4 5)
  have v5 := vertex (c 0 5) (c 1 5) (c 2 5) (c 3 5) (c 4 5)
  have t012 := triple (c 0 1) (c 0 2) (c 1 2)
    (fun eq => h ⟨0, 1, 2, by decide, by decide, eq⟩)
  have t013 := triple (c 0 1) (c 0 3) (c 1 3)
    (fun eq => h ⟨0, 1, 3, by decide, by decide, eq⟩)
  have t014 := triple (c 0 1) (c 0 4) (c 1 4)
    (fun eq => h ⟨0, 1, 4, by decide, by decide, eq⟩)
  have t015 := triple (c 0 1) (c 0 5) (c 1 5)
    (fun eq => h ⟨0, 1, 5, by decide, by decide, eq⟩)
  have t023 := triple (c 0 2) (c 0 3) (c 2 3)
    (fun eq => h ⟨0, 2, 3, by decide, by decide, eq⟩)
  have t024 := triple (c 0 2) (c 0 4) (c 2 4)
    (fun eq => h ⟨0, 2, 4, by decide, by decide, eq⟩)
  have t025 := triple (c 0 2) (c 0 5) (c 2 5)
    (fun eq => h ⟨0, 2, 5, by decide, by decide, eq⟩)
  have t034 := triple (c 0 3) (c 0 4) (c 3 4)
    (fun eq => h ⟨0, 3, 4, by decide, by decide, eq⟩)
  have t035 := triple (c 0 3) (c 0 5) (c 3 5)
    (fun eq => h ⟨0, 3, 5, by decide, by decide, eq⟩)
  have t045 := triple (c 0 4) (c 0 5) (c 4 5)
    (fun eq => h ⟨0, 4, 5, by decide, by decide, eq⟩)
  have t123 := triple (c 1 2) (c 1 3) (c 2 3)
    (fun eq => h ⟨1, 2, 3, by decide, by decide, eq⟩)
  have t124 := triple (c 1 2) (c 1 4) (c 2 4)
    (fun eq => h ⟨1, 2, 4, by decide, by decide, eq⟩)
  have t125 := triple (c 1 2) (c 1 5) (c 2 5)
    (fun eq => h ⟨1, 2, 5, by decide, by decide, eq⟩)
  have t134 := triple (c 1 3) (c 1 4) (c 3 4)
    (fun eq => h ⟨1, 3, 4, by decide, by decide, eq⟩)
  have t135 := triple (c 1 3) (c 1 5) (c 3 5)
    (fun eq => h ⟨1, 3, 5, by decide, by decide, eq⟩)
  have t145 := triple (c 1 4) (c 1 5) (c 4 5)
    (fun eq => h ⟨1, 4, 5, by decide, by decide, eq⟩)
  have t234 := triple (c 2 3) (c 2 4) (c 3 4)
    (fun eq => h ⟨2, 3, 4, by decide, by decide, eq⟩)
  have t235 := triple (c 2 3) (c 2 5) (c 3 5)
    (fun eq => h ⟨2, 3, 5, by decide, by decide, eq⟩)
  have t245 := triple (c 2 4) (c 2 5) (c 4 5)
    (fun eq => h ⟨2, 4, 5, by decide, by decide, eq⟩)
  have t345 := triple (c 3 4) (c 3 5) (c 4 5)
    (fun eq => h ⟨3, 4, 5, by decide, by decide, eq⟩)
  have join {a b c d : Nat} (e : a = b) (f : c = d) : a + c = b + d := by rw [e, f]
  have lo := join
    (join (join (join t012 t013) (join t014 (join t015 t023))) (join (join t024 t025) (join t034 (join t035 t045))))
    (join (join (join t123 t124) (join t125 (join t134 t135))) (join (join t145 t234) (join t235 (join t245 t345))))
  have hi := (Nat.add_le_add (Nat.add_le_add v0 (Nat.add_le_add v1 v2)) (Nat.add_le_add v3 (Nat.add_le_add v4 v5)))
  have clash {a b : Nat} (p : a = 40) (q : b ≤ 36) (same : a = b) : False := by
    rw [← same, p] at q
    exact (by decide : ¬ 40 ≤ 36) q
  exact False.elim (clash lo hi (by ac_rfl))

theorem threshold : Forces 6 ∧ ∀ n : Nat, n < 6 → ¬ Forces n := ⟨upper, lower⟩

#print axioms upper
#print axioms threshold

end Counting
