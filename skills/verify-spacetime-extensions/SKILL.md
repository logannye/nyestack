---
name: verify-spacetime-extensions
description: Test whether a spacetime admits an extension across a proposed boundary. Use for coordinate singularities, causal structure, geodesic incompleteness, Cauchy horizons and regularity in cosmic censorship claims.
---

# Decide which extension a boundary admits

Fix the original connected, time-oriented Lorentzian manifold, signature, dimension and atlas. State the proposed extension class. Metric regularity, weak field equations, causality and admissible matter can change the answer independently. For geometry inferred from measurements, first check [what the data determine](../test-emergent-geometry/SKILL.md).

1. **Locate a geometric witness.** Specify a curve or sequence approaching the boundary and why it escapes compact subsets of the original manifold. For geodesics fix affine normalization and justify finite parameter length and failure to continue internally. Distinguish a missing endpoint, a diverging coordinate, a curvature invariant and a component in a transported frame.
2. **Test a candidate chart.** Give the open overlap, smooth transition and inverse there. Pull back the target metric, check signature and nondegeneracy at the new points and match time orientation. Verify that the embedding is isometric with proper open image. Check Hausdorff separation and the global manifold conditions when gluing patches. Prove any extra field equations and matching conditions across the boundary separately.
3. **Try to exclude alternatives.** An obstruction must cover every permitted embedding or clearly identify the omitted alternatives. For example a diverging scalar curvature along a curve precludes its convergence to a regular C² metric point. Show why any proposed extension has the required endpoint before inferring global inextendibility. The failure of one chart does not suffice.
4. **Check quantifiers.** With other requirements fixed, a C² extension is also C⁰. Excluding C² extensions leaves C⁰ open. Separate a maximal globally hyperbolic development from arbitrary Lorentzian extensions. For a genericity claim name the data class, topology, exceptional set and perturbation argument. One exact solution alone cannot establish it.

Return an explicit chart or obstruction, eligible boundaries, regularity, causal restrictions and missing cases in the [physics workflow](../engineering-mode/references/physics.md). Match the initial data and gauge of any [relativistic evolution](../verify-relativistic-evolution/SKILL.md) before importing a numerical witness.

## A removable coordinate boundary

Take t real, x > 0 and ds² = −κx dt² + dx²/(κx) with κ > 0. Write v = t + a log x. On the overlap t = v − a log x, so gᵥᵥ = −κx, gᵥₓ = κa and gₓₓ = (1/κ − κa²)/x. Choosing a = 1/κ gives a smooth metric of determinant −1 on the whole (v,x) plane. The overlap map identifies the original manifold with the proper open subset x > 0 of the (v,x) plane, preserving the future direction ∂ₜ by choosing the timelike field ∂ᵥ + (κx − 1)∂ₓ/2 as future. Its squared norm is −1.

Run the [example](scripts/example.py) here with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

The script checks cancellation and the determinant with rational coefficients. At κ = 2, a = 1/2 succeeds, whereas a = 0 leaves a pole despite the same determinant. A separate comparison tests the direction of regularity implications conditional on the same underlying extension problem.
