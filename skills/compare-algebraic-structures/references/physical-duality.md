# Test a physical duality

Fix the physical sectors and which observables, preparations, boundary conditions, compositions and time evolution must be preserved. Specify the direction of state and observable maps. For an algebra map F from A to B, states on B pull back by ω ↦ ω ∘ F. To send a state on A forward require an inverse on the asserted sector or a separate extension argument.

1. Describe the quotient by constraints and the domains of unbounded operators. Test whether both maps respect representative changes and preserve products, linear combinations, adjoints and units. Separate a reversed product convention or a map into the opposite algebra from an ordinary isomorphism.
2. Check both round trips on the named sector. If a round trip is a projection, exhibit a discarded state. For maps defined up to symmetry, supply the comparison and its compatibility with composition.
3. Verify the pairing of preparations with observables and the intertwining of evolution, including its time and coupling conventions. Check a charged boundary, a sector absent from a proposed dictionary and an observable outside the generators. Use [gauge reduction](../../verify-gauge-reductions/SKILL.md) if the dictionary first quotients a redundancy.
4. Pass both sets of hypotheses and the map to [joint realization](../../integrate-formal-theories/SKILL.md). If different workers fixed different boundaries, clocks or Hilbert spaces, reopen the join. State the common subalgebra or the first failed law.

## An isospectral trap

From `compare-algebraic-structures` run the [two-level example](../scripts/physical_duality.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/physical_duality.py
```

On the real two-by-two matrix algebra let P exchange the coordinate vectors. F(A) = PAP exchanges the boundary vectors e₀ and e₁ and transports the evolution step diag(1,−1) to diag(−1,1). The dual boundary expectation of F(A) equals A₀₀. Keeping e₀ instead breaks that pairing even though the algebra map still works.

The involution G(A) = PAᵀP preserves spectra by transposition and similarity. It also passes the step and swapped-boundary tests. But E₀₀E₀₁ = E₀₁ while G(E₀₀)G(E₀₁) = 0. Restricting to the diagonal algebra restores multiplicativity and removes the off-diagonal observables from the claim.

The code checks matrix units. Linearity and bilinearity extend the stated checks to the indicated finite algebras. The two directions coincide because both maps square to the identity. A proposed continuum duality still needs domain, limit, state-space and sector arguments.
