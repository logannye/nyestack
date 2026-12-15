---
name: prove-regularity-estimates
description: Derive or challenge a priori regularity estimates, compactness and continuation for solutions of differential equations, including weak limits and boundary conditions.
---

# Track the regularity needed to continue the argument

Write the equation, domain, initial and boundary data, dimension and solution concept. Specify which norm, derivatives and time interval the conclusion requires. Use [equation verification](../verify-differential-equations/SKILL.md) for the distinct question of a computed approximation’s error.

1. **Start where calculations are justified.** State whether testing, differentiation and integration by parts are legal in the given class. If using regularization, retain commutator errors, traces, boundary fluxes and the dependence on the smoothing parameter.
2. **Close the estimate.** Give the energy or local inequality. Show which coercive term absorbs each error, including the coefficient and any smallness assumption. Check scaling, derivative count and allowed exponents in every embedding. For a local estimate state radius loss, covering multiplicity and boundary patches. Use [uniform estimates](../prove-uniform-bounds/SKILL.md) when constants must survive refinement.
3. **Pass to a solution.** Name the topology of convergence of each factor and the compactness or cancellation that justifies each nonlinear product. Look for concentration, oscillation or escape to infinity. Test the claim on a rescaled bump that keeps the controlled quantity bounded. Preserve the boundary conditions and the common subsequence.
4. **Check continuation.** Identify the precise norm and time integrability in the restart criterion. Show how the estimate supplies a lifespan beyond the proposed final time. Record any missing uniqueness claim separately. A failure to close the estimate alone leaves regularity open.

Return the strongest justified regularity, data dependence, estimate and the first unproved passage in the [mathematics workflow](../engineering-mode/references/mathematics.md). If separate workers prove interior, boundary and compactness lemmas, match the domain, exponents, final time and data class before using them together.

## Concentration of derivative energy

On [−1,1] take the continuous, piecewise affine function of height h at zero, falling linearly to zero at ±r and zero elsewhere. Its weak derivative equals the slope on each piece since the function is continuous. Integrating gives squared L² norm 2rh²/3 and squared derivative norm 2h²/r.

From this skill directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

Set r = 1/m². With h = 1/m the functions converge uniformly to zero but the derivative energy stays at 2. With h = 1/m² the energy is 2/m² and the functions converge strongly in H¹. The example integrates three scales exactly. The formulas give the limit and demonstrate a gap in a proposed compactness argument. These profiles carry no claim of solving a particular equation.
