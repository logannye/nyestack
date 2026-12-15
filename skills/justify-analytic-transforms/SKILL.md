---
name: justify-analytic-transforms
description: Justify exchanging limits, sums, derivatives and integrals, or moving contours and extending transform identities across domains of analyticity.
---

# Justify each exchange of operations

Write the desired identity with all parameters, domains, branches and orders of operations visible. Keep finite truncations in the argument until the limiting step is justified. An algebraic identity on each truncation leaves a question about the remainder.

1. **Specify the object on both sides.** For a transform pin normalization, measure, contour and parameter range. Distinguish ordinary convergence from principal value, summability or analytic continuation. Record singularities, cuts, poles, endpoints and behavior at infinity.
2. **Prove the operation is legal.** For Tonelli or Fubini check σ-finiteness of the measures or justify an applicable alternative. For nonnegative integrands check measurability and possible infinite values. For signed terms prove absolute integrability or supply another theorem that covers the precise order. To differentiate under an integral prove almost everywhere convergence of the difference quotients with a common integrable majorant, or verify all hypotheses of an alternative theorem. For a contour shift account for residues with the correct orientation and bound the connecting arcs.
3. **Control what is discarded.** Track the dependence of each remainder on every cutoff and parameter. If a downstream step varies the parameter, check [uniform bounds](../prove-uniform-bounds/SKILL.md). For continuation identify a common domain where the functions coincide and explain how uniqueness extends the identity. Check convergence of the original integral separately at new points.
4. **Attack the boundary.** Try two paths of truncation, reverse the order, approach a singularity or remove damping. A failed sufficient condition alone leaves the exchange unresolved. Distinct limiting values refute an assertion of a common limit.

Return a line-by-line list of transformations, justifications, remainder estimates and the domain of the surviving identity in the [mathematics workflow](../engineering-mode/references/mathematics.md). Give parallel workers identical cutoff definitions. Join their bounds only along compatible limits.

## A double series with a boundary term

In row i ≥ 1 put q^(i−1) in column i and its negative in column i+1. All other entries vanish. Every row sums to zero. Summing over rows first gives 1 in column one and q^(j−1) − q^(j−2) in column j ≥ 2. The first N column sums therefore total q^(N−1).

From this skill directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

For q = 1 the N by N rectangle sums to 1 while the N by N+1 rectangle sums to 0. The two iterated limits also disagree. For q = 1/2 the sum of absolute values is 2 times the geometric sum, hence 4. Both orders now give zero. The script checks four sizes. Cancellation and the geometric sum give the argument for all sizes.
