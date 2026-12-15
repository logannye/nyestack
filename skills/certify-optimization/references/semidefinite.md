# Reconstruct a semidefinite certificate

Work from the original problem, its units and the permitted transformations. Keep a solver's variable ordering, symmetric storage convention, objective offset, row scales and any face reduction in a decoding table. Recover rational data from the problem definition. Rounding an approximate coefficient changes the problem unless a separate perturbation argument covers it.

For real symmetric matrices write ⟨A,X⟩ = tr(AᵀX). Both off-diagonal entries count. The [checker](../scripts/semidefinite.py) handles

- maximizing ⟨C,X⟩ over X positive semidefinite with ⟨Aᵢ,X⟩ = bᵢ,
- upper bounds b·y for unrestricted y with S = Σ yᵢ Aᵢ − C positive semidefinite.

For feasible X, b·y − ⟨C,X⟩ = tr(SX) ≥ 0 by factoring S and summing nonnegative quadratic forms. This uses weak duality alone. A dual witness alone does not establish feasibility. Matching witnesses prove the finite optimal value and attainment. For a minimization of −C negate and reverse the returned endpoints. Apply offsets **after** decoding.

## Replay

From `certify-optimization` with Python 3.10 or newer run

```sh
python3 -IB scripts/semidefinite.py
```

Here A₁ = I, b₁ = 1 and C = diag(0,1). The feasible projector X = C and multiplier y = 1 meet at 1. The slack diag(1,0) is singular. With y smaller by 10⁻¹² the second diagonal is negative. Even a tiny violation invalidates that upper bound.

For your own small model, call `certify(c, operators, rhs, x=X, y=y)` with nested lists of integers, rational strings or Fractions. Omit either witness to leave its endpoint unknown. The routine recomputes the slack. Exact elimination removes a positive pivot by a Schur complement. A zero pivot requires an entirely zero row since otherwise a two-by-two principal minor is negative. A failed check rejects the witness and leaves the optimizer's actual value open. Limit input size before running exact arithmetic on unfamiliar data.

## Transfer to physics

Have a separate worker use [certificate lifting](../../lift-computational-certificates/SKILL.md) to prove that every allowed physical state maps to a feasible matrix with the required objective relation. For an outer relaxation only the upper endpoint transfers automatically under objective equality. A lower bound requires a physical realization. Check complex Hermitian embeddings, symmetries and normalization factors before import. For a continuum of inequalities require a proof on the whole domain, for example a positive polynomial decomposition or interval coverage with tails. Agreement at grid nodes alone leaves gaps.

Return the encoded and decoded systems, exact endpoints, proof of the implication and every outstanding dimension or cutoff limit. The example covers finite rational equality systems. It provides no strong duality theorem, large solver, or machine-checked implementation proof.
