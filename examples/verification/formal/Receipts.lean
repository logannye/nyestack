import Std

/- The trusted planner supplies distinct normalized (guarantee, check) IDs.
   An issuer is paired with that ID. The plan digest also binds generation.
   Code 0 is pass, 1 is fail and 2 is unknown. Only 0 can contribute.
   This layer assumes valid parsing and authentication by the caller. -/
namespace Receipts

structure Row where
  obligation : Nat
  issuer : Nat
  generation : Nat
  digest : Nat
  status : Nat

def accept (required : List (Nat × Nat)) (generation digest : Nat) (rows : List Row) : Bool :=
  !required.isEmpty &&
  decide (rows.map Row.obligation).Nodup &&
  required.all (fun item => rows.any fun r => (r.obligation, r.issuer) == item) &&
  rows.all fun r =>
    required.contains (r.obligation, r.issuer) &&
    r.generation == generation && r.digest == digest && r.status == 0

theorem exact (required : List (Nat × Nat)) (generation digest : Nat) (rows : List Row) :
    accept required generation digest rows = true ↔
      ((required ≠ [] ∧ (rows.map Row.obligation).Nodup) ∧
       (∀ item ∈ required, ∃ r ∈ rows, (r.obligation, r.issuer) = item)) ∧
      ∀ r ∈ rows, (((r.obligation, r.issuer) ∈ required ∧ r.generation = generation) ∧
        r.digest = digest) ∧ r.status = 0 := by
  letI : LawfulBEq Nat := { rfl := Nat.beq_refl _, eq_of_beq := Nat.eq_of_beq_eq_true }
  simp [accept]

theorem complete (required : List (Nat × Nat)) (generation digest : Nat) (rows : List Row)
    (ok : accept required generation digest rows = true) (key owner : Nat)
    (wanted : (key, owner) ∈ required) :
    ∃ r ∈ rows, r.obligation = key ∧ r.issuer = owner ∧ r.generation = generation ∧
      r.digest = digest ∧ r.status = 0 := by
  obtain ⟨⟨_, cover⟩, valid⟩ := (exact required generation digest rows).mp ok
  obtain ⟨r, inside, eq⟩ := cover (key, owner) wanted
  obtain ⟨⟨⟨_, g⟩, d⟩, s⟩ := valid r inside
  exact ⟨r, inside, congrArg Prod.fst eq, congrArg Prod.snd eq, g, d, s⟩

#print axioms exact
#print axioms complete
end Receipts
