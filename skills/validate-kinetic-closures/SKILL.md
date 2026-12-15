---
name: validate-kinetic-closures
description: Decide which kinetic moments determine transport or permit an accurate closure. Use for distribution functions, fluid limits, constitutive fluxes, collision operators and validity across collisional regimes.
---

# Test a moment closure against the kinetic law

Write the target as a prediction of an omitted flux, stress, source or distribution from specified data. Include allowed history, gradients and boundary information. An obstruction to instantaneous closure leaves a closure with memory open.

1. **Derive the hierarchy.** Give the distribution, velocity measure, species, force, collisions and boundary law. Multiply by each test moment and integrate, retaining velocity boundary terms. In free transport ∂ₜf + v∂ₓf = 0, raw moments obey ∂ₜMⱼ + ∂ₓMⱼ₊₁ = 0 when differentiation under the integral is justified. Track factors such as 1/2 for energy. Distinguish a raw third moment from a heat flux in the local rest frame.
2. **Challenge determinacy.** State the admissible distributions and construct two with identical inputs but different targets. Half their target distance lower bounds the worst absolute error of a single prediction. A flux difference at one point need not yield a difference of divergences. Test the actual claimed output. For exact evolution under projection use [coarse graining](../verify-coarse-graining/SKILL.md).
3. **Check realizability.** Reconstruct a nonnegative distribution or certify existence under the required support. For instance M₀M₂ ≥ M₁² is necessary by Cauchy–Schwarz. Verify collision invariants, characteristic speeds, entropy sign and the equilibrium limit against the chosen law. Trace entropy exchange at boundaries and verify [discrete balances](../verify-conservative-discretizations/SKILL.md) separately.
4. **Bound the regime.** Specify the Knudsen number, relaxation times, anisotropy and distance from equilibrium. Compare independent kinetic solutions over the requested range, including boundary layers, transients and distribution tails. Refine velocity space and the physical grid separately. Keep observed discrepancies distinct from a uniform error estimate. For a limiting theorem identify the compactness and [regularity](../prove-regularity-estimates/SKILL.md) needed to pass nonlinear fluxes.

In the [physics workflow](../engineering-mode/references/physics.md) pass the moment definitions, admissible support, separating pair or bound, dimensionless range and unresolved fluxes to the evolution worker. Recheck the closure if collisions populate velocities outside the accepted support.

## Same energy, different flux

Run the [example](scripts/example.py) here with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

Each particle has unit mass. Five velocities of each sign ±2 give the same (M₀,M₁,M₂) = (10,0,40) as eight −1 and two +4. The cubic sums differ by 120. Every deterministic prediction from these three moments has absolute error at least 60 on one population. On support {−2,2} the identity v³ = 4v gives M₃ = 4M₁ exactly. The example checks this restriction before using it.

[Replay the Lean proof](references/Kinetic.lean) of the obstruction and restricted identity. For parallel work, use the [two independent lemmas](examples/kinetic.json) and [reviewed leaves](examples/reviewed.json) in the [physics guide](../engineering-mode/references/physics.md#resume-a-proof).
