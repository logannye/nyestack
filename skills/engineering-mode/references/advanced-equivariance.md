# Symmetry and linear observations

Linear observations on modules over a commutative ring descend to the quotient by differences. Normalized averaging needs a finite group whose order is nonzero in the field. Recovering a linear observation of a symmetric array from its total needs a nonempty finite index type. Both external ports remain visible in the ledger.

[Optional profile](science-foundations.md) · [Checked cases and assumptions](advanced-clients.json)

```lean
import ColumnBalance
import Mathlib.LinearAlgebra.Dual.Lemmas
import Mathlib.LinearAlgebra.Pi

/-!
# Which linear observations survive a symmetry?

An action on a module is a homomorphism into the endomorphisms. The action of the
inverse group element supplies each inverse. Quotienting by the span of all action
differences gives the coinvariants. This construction keeps exactly the invariant
linear observations. It may identify vectors in distinct orbits.

Averaging needs the group order to be invertible for normalization. The quotient,
its dual and the classification for permutations need no division.
-/

namespace NyeStack.Equivariance

noncomputable section

variable {G R V W : Type*} [Group G] [CommRing R] [AddCommGroup V] [Module R V]
  [AddCommGroup W] [Module R W] (ρ : G →* Module.End R V)

def differences : Submodule R V :=
  Submodule.span R {x | ∃ g v, x = ρ g v - v}

def Invariant (f : V →ₗ[R] W) : Prop := ∀ g v, f (ρ g v) = f v

theorem invariantKernel (f : V →ₗ[R] W) :
    Invariant ρ f ↔ differences ρ ≤ LinearMap.ker f := by
  rw [differences, Submodule.span_le]
  constructor
  · rintro h _ ⟨g, v, rfl⟩
    exact LinearMap.mem_ker.mpr (by rw [map_sub, h g v, sub_self])
  · intro h g v
    have hz := LinearMap.mem_ker.mp (h ⟨g, v, rfl⟩)
    exact sub_eq_zero.mp ((map_sub f _ _).symm.trans hz)

theorem projectionInvariant : Invariant ρ (differences ρ).mkQ :=
  (invariantKernel ρ _).mpr (by rw [Submodule.ker_mkQ])

/-- An invariant observation has a unique linear decoder on coinvariants.
Conversely, any such decoder gives an invariant observation. -/
theorem universal (f : V →ₗ[R] W) :
    Invariant ρ f ↔ ∃! q : (V ⧸ differences ρ) →ₗ[R] W, q.comp (differences ρ).mkQ = f := by
  constructor
  · intro hf
    have hk := (invariantKernel ρ f).mp hf
    refine ⟨(differences ρ).liftQ f hk, (differences ρ).liftQ_mkQ f hk, ?_⟩
    intro q hq
    apply LinearMap.ext
    intro x
    obtain ⟨v, rfl⟩ := (differences ρ).mkQ_surjective x
    exact LinearMap.congr_fun hq v
  · rintro ⟨q, rfl, _⟩ g v
    exact congrArg q (projectionInvariant ρ g v)

/-- An invariant functional is precisely one that vanishes on all differences. -/
theorem annihilator (f : Module.Dual R V) :
    Invariant ρ f ↔ f ∈ (differences ρ).dualAnnihilator := by
  rw [invariantKernel, Submodule.mem_dualAnnihilator]
  rfl

/-- Pullback is the linear equivalence from the dual of the quotient onto this submodule. -/
def dualEquiv : Module.Dual R (V ⧸ differences ρ) ≃ₗ[R] (differences ρ).dualAnnihilator :=
  (differences ρ).dualQuotEquivDualAnnihilator

/-- The pairing on representatives uniquely determines an invariant functional. -/
theorem duality (f : Module.Dual R V) :
    Invariant ρ f ↔ ∃! φ : Module.Dual R (V ⧸ differences ρ), ∀ v, φ ((differences ρ).mkQ v) = f v := by
  rw [universal]
  exact existsUnique_congr (fun _ => LinearMap.ext_iff)

section Averaging

variable {K X : Type*} [Field K] [Module K V] [Fintype G]

def average (K : Type*) [Field K] [Module K V] (u : G → V) : V :=
  (Fintype.card G : K)⁻¹ • ∑ g, u g

omit [Group G] in
theorem reindex (u : G → V) (σ : Equiv.Perm G) :
    average K (fun g => u (σ g)) = average K u := by
  unfold average
  rw [Equiv.sum_comp σ u]

omit [Group G] in
theorem normalized (h : (Fintype.card G : K) ≠ 0) (v : V) :
    average K (fun _ : G => v) = v := by
  rw [average, Finset.sum_const, Finset.card_univ, ← Nat.cast_smul_eq_nsmul K, inv_smul_smul₀ h]

/-- Features may be nonlinear. The average is invariant under every input
transformation and leaves an already invariant feature unchanged. -/
theorem orbitPooling [MulAction G X] (h : (Fintype.card G : K) ≠ 0) (feature : X → V) :
    (∀ (a : G) x, average K (fun g : G => feature (g • a • x)) =
      average K (fun g : G => feature (g • x))) ∧
    ((∀ (g : G) x, feature (g • x) = feature x) →
      ∀ x, average K (fun g : G => feature (g • x)) = feature x) := by
  constructor
  · intro a x
    simp_rw [← mul_smul]
    exact reindex (K := K) (fun g : G => feature (g • x)) (Equiv.mulRight a)
  · intro hf x
    simp_rw [hf]
    exact normalized h (feature x)

variable (τ : G →* Module.End K V)

def projector : V →ₗ[K] V := (Fintype.card G : K)⁻¹ • ∑ g, τ g

theorem projectorApply (v : V) : projector τ v = average K (fun g => τ g v) := by
  simp [projector, average, LinearMap.sum_apply]

theorem projectorInvariant : Invariant τ (projector τ) := by
  intro a v
  have mul (g : G) : τ g (τ a v) = τ (g * a) v := by rw [map_mul, mul_apply_eq_comp]
  simp only [projectorApply, mul]
  exact reindex (K := K) (fun g => τ g v) (Equiv.mulRight a)

/-- A normalized group average selects one vector in each quotient class.
This recovery concerns the quotient class. It need not recover the original vector. -/
theorem averageSection (h : (Fintype.card G : K) ≠ 0) :
    ∃! s : (V ⧸ differences τ) →ₗ[K] V, s.comp (differences τ).mkQ = projector τ ∧
      (differences τ).mkQ.comp s = LinearMap.id := by
  obtain ⟨s, hs, unique⟩ := (universal τ _).mp (projectorInvariant τ)
  refine ⟨s, ⟨hs, ?_⟩, fun t ht => unique t ht.1⟩
  apply LinearMap.ext
  intro x
  obtain ⟨v, rfl⟩ := (differences τ).mkQ_surjective x
  have hs' : s ((differences τ).mkQ v) = projector τ v := LinearMap.congr_fun hs v
  rw [LinearMap.comp_apply, hs', LinearMap.id_apply, projectorApply]
  unfold average
  rw [map_smul, map_sum]
  simp_rw [show ∀ g, (differences τ).mkQ (τ g v) = (differences τ).mkQ v from
    fun g => projectionInvariant τ g v]
  exact normalized h _

/-- Left multiplication reindexes the average too. Its output is a fixed
vector, and a second averaging step leaves it unchanged. -/
theorem fixedProjection (h : (Fintype.card G : K) ≠ 0) (v : V) :
    (∀ g, τ g (projector τ v) = projector τ v) ∧ projector τ (projector τ v) = projector τ v := by
  have fixed (g : G) : τ g (projector τ v) = projector τ v := by
    rw [projectorApply, average, map_smul, map_sum]
    have mul (a : G) : τ g (τ a v) = τ (g * a) v := by rw [map_mul, mul_apply_eq_comp]
    simp_rw [mul]
    exact reindex (K := K) (fun a => τ a v) (Equiv.mulLeft g)
  refine ⟨fixed, ?_⟩
  rw [projectorApply]
  simp_rw [fixed]
  exact normalized h _

end Averaging

section Relabeling

variable (R V : Type*) [CommRing R] [AddCommGroup V] [Module R V] (I : Type*)

/-- Reindexing by the inverse makes this a left action. -/
def permute : Equiv.Perm I →* Module.End R (I → V) where
  toFun σ := LinearMap.funLeft R V σ.symm
  map_one' := rfl
  map_mul' _ _ := rfl

theorem singleClass [DecidableEq I] (i j : I) (v : V) :
    (differences (permute R V I)).mkQ (Pi.single i v) =
      (differences (permute R V I)).mkQ (Pi.single j v) := by
  have swap : permute R V I (Equiv.swap i j) (Pi.single i v) = Pi.single j v := by
    funext k
    change (Pi.single i v : I → V) ((Equiv.swap i j).symm k) = (Pi.single j v : I → V) k
    simp only [Pi.single_apply, Equiv.symm_apply_eq, Equiv.swap_apply_left]
  rw [← swap, projectionInvariant]

variable [Fintype I]

def total : (I → V) →ₗ[R] V where
  toFun x := ∑ i, x i
  map_add' _ _ := by simp [Finset.sum_add_distrib]
  map_smul' _ _ := by simp [Finset.smul_sum]

theorem totalInvariant : Invariant (permute R V I) (total R V I) :=
  fun σ x => Equiv.sum_comp σ.symm x

variable [DecidableEq I]

theorem classTotal (i : I) (x : I → V) :
    (differences (permute R V I)).mkQ x =
      (differences (permute R V I)).mkQ (Pi.single i (∑ j, x j)) := by
  let p := (differences (permute R V I)).mkQ
  calc
    p x = p (∑ j, Pi.single j (x j)) := congrArg p (Finset.univ_sum_single x).symm
    _ = ∑ j, p (Pi.single i (x j)) := by
      rw [map_sum]
      exact Finset.sum_congr rfl (fun j _ => singleClass R V I j i (x j))
    _ = p (Pi.single i (∑ j, x j)) :=
      (map_sum (p.comp (LinearMap.single R (fun _ : I => V) i)) x Finset.univ).symm

/-- Pooling by a sum realizes the quotient exactly. Its inverse may place the
whole sum at any one index. No division by the number of indices is involved. -/
theorem permutationQuotient (i : I) :
    ∃ e : ((I → V) ⧸ differences (permute R V I)) ≃ₗ[R] V,
      ∀ x, e ((differences (permute R V I)).mkQ x) = ∑ j, x j := by
  let p := (differences (permute R V I)).mkQ
  obtain ⟨q, hq, _⟩ := (universal _ _).mp (totalInvariant R V I)
  have eval (x : I → V) : q (p x) = ∑ j, x j := LinearMap.congr_fun hq x
  let inject := p.comp (LinearMap.single R (fun _ : I => V) i)
  have left : q.comp inject = LinearMap.id := by
    apply LinearMap.ext
    intro v
    change q (p (Pi.single i v)) = v
    rw [eval]
    simp
  have right : inject.comp q = LinearMap.id := by
    apply LinearMap.ext
    intro y
    obtain ⟨x, rfl⟩ := (differences (permute R V I)).mkQ_surjective y
    change p (Pi.single i (q (p x))) = p x
    rw [eval]
    exact (classTotal R V I i x).symm
  exact ⟨LinearEquiv.ofLinearMap q inject left right, eval⟩

/-- Every linear observation invariant under arbitrary relabeling is uniquely
a linear readout of the total. The converse needs only invariance of the sum. -/
theorem pooledIff {Y : Type*} [AddCommGroup Y] [Module R Y] (i : I) (f : (I → V) →ₗ[R] Y) :
    Invariant (permute R V I) f ↔ ∃! d : V →ₗ[R] Y, ∀ x : I → V, f x = d (∑ j, x j) := by
  constructor
  · intro h
    obtain ⟨q, hq, _⟩ := (universal _ f).mp h
    obtain ⟨e, he⟩ := permutationQuotient R V I i
    let d := q.comp e.symm.toLinearMap
    have read (x : I → V) : f x = d (∑ j, x j) := by
      change f x = q (e.symm (∑ j, x j))
      rw [← he, e.symm_apply_apply]
      exact (LinearMap.congr_fun hq x).symm
    refine ⟨d, read, fun g hg => ?_⟩
    apply LinearMap.ext
    intro v
    simpa using (hg (Pi.single i v)).symm.trans (read (Pi.single i v))
  · rintro ⟨d, hd, _⟩ σ x
    rw [hd, hd x]
    exact congrArg d (totalInvariant R V I σ x)

omit [Fintype I] in
/-- A marked coordinate cannot be decoded, even with a nonlinear decoder. -/
theorem markedLost (i j : I) (h : i ≠ j) (v : V) (hv : v ≠ 0) :
    ¬∃ read : ((I → V) ⧸ differences (permute R V I)) → V,
      ∀ x : I → V, read ((differences (permute R V I)).mkQ x) = x i := by
  rintro ⟨read, hr⟩
  have bad := congrArg read (singleClass R V I i j v)
  rw [hr, hr, Pi.single_eq_same, Pi.single_eq_of_ne h] at bad
  exact hv bad

end Relabeling

/-- Even a symmetric test may fail to descend when linearity is dropped.
Two equal unit entries and two units concentrated at one site have the same class. -/
theorem nonlinearLost :
    (∀ σ (x : Bool → ℤ), (∀ i, permute ℤ ℤ Bool σ x i = 1) ↔ ∀ i, x i = 1) ∧
    ¬∃ read : ((Bool → ℤ) ⧸ differences (permute ℤ ℤ Bool)) → Prop,
      ∀ x, read ((differences (permute ℤ ℤ Bool)).mkQ x) ↔ ∀ i, x i = 1 := by
  constructor
  · intro σ x
    change (∀ i, x (σ.symm i) = 1) ↔ _
    exact ⟨fun h i => by simpa using h (σ i), fun h i => h _⟩
  · rintro ⟨read, hr⟩
    have h := (hr (fun _ => 1)).mpr (fun _ => rfl)
    rw [classTotal ℤ ℤ Bool false, hr] at h
    have bad := h true
    simp at bad

section Ledger

variable {I J : Type} [Fintype I]

theorem dotTotal (w x : I → ℕ) :
    ColumnBalance.dot w x Finset.univ.toList = ∑ i, w i * x i := by
  classical
  have dot (is : List I) : ColumnBalance.dot w x is = (is.map fun i => w i * x i).sum := by
    induction is with
    | nil => rfl
    | cons i is ih => rw [ColumnBalance.dot, ih, List.map_cons, List.sum_cons]
  rw [dot, ← List.sum_toFinset _ (Finset.nodup_toList _), Finset.toList_toFinset]

/-- Convert each stock to a common counting unit before forgetting its site. -/
def amounts (w x : I → ℕ) : I → ℤ := fun i => ↑(w i * x i)

/-- A ledger equality on counts transports to every linear observation of the
converted amounts that ignores site labels. Both external ports stay explicit. -/
theorem ledgerTransfer {Y : Type*} [AddCommGroup Y] [DecidableEq I] (i : I)
    (w : I → ℕ) (p q : J → I → ℕ) (balanced : ∀ a, ∑ j, w j * p a j = ∑ j, w j * q a j)
    {xs : List (J × ℕ)} {x y input output : I → ℕ}
    (t : ColumnBalance.Ledger p q xs x y input output)
    (f : (I → ℤ) →ₗ[ℤ] Y) (hf : Invariant (permute ℤ ℤ I) f) :
    f (amounts w x) + f (amounts w input) = f (amounts w y) + f (amounts w output) := by
  have counts := ColumnBalance.boundary Finset.univ.toList w p q
    (fun a => by rw [dotTotal, dotTotal, balanced a]) t
  simp only [dotTotal] at counts
  obtain ⟨d, hd, _⟩ := (pooledIff ℤ ℤ I i f).mp hf
  rw [← map_add, ← map_add, hd, hd]
  apply congrArg d
  simp only [Pi.add_apply, amounts, Finset.sum_add_distrib, ← Nat.cast_sum, ← Nat.cast_add, counts]

end Ledger

end
end NyeStack.Equivariance
```
