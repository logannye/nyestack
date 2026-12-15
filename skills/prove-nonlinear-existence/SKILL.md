---
name: prove-nonlinear-existence
description: Prove a true solution lies near a numerical approximation. Use for a posteriori existence, radii polynomials, validated Newton maps, inverse bounds and unresolved modes.
---

# Turn a small residual into an existence argument

Name the equation F(u) = 0, the approximate solution ū and the neighborhood in which the claim must hold. A zero of the projected equations may leave every discarded mode wrong. Decide separately whether you need existence, uniqueness within a ball, continuation or completeness of the solution list.

1. **Build the space.** Specify complete normed spaces X and Y, F’s domain in X, data, constraints and all boundary or phase conditions. Prove products, derivatives and traces land in the claimed spaces. Resolve translation or gauge kernels explicitly. If using a weak formulation, state what recovers the original solution class.
2. **Construct the map.** For T(u) = u − A F(u), show that A maps the residual space to X. Prove that A is injective on the relevant residuals or otherwise that T(u) = u implies F(u) = 0. A left inverse on a finite block can still annihilate the tail. Treat any free parameters as unknowns with matching constraints.
3. **Bound the whole ball.** Recompute the [residual](../verify-differential-equations/SKILL.md) including the lifted approximation and omitted equations. Bound ‖A F(ū)‖ by Y₀. For a proposed radius r bound the Lipschitz constant of T by q(r), for example via a derivative bound on the closed ball. Include the two off-diagonal blocks coupling retained and omitted modes. Use [certified enclosures](../certify-numerical-computation/SKILL.md) for numerical operations and [uniform bounds](../prove-uniform-bounds/SKILL.md) for infinite families.
4. **Decide the implication.** For r > 0 verify the ball lies in the domain, q(r) < 1 and Y₀ + q(r)r ≤ r. Completeness and contraction give a unique fixed point in this ball. For a different existence theorem supply its own hypotheses and uniqueness scope. If a bound fails, report the open inequality. It does not refute existence.

For a [joint proof](../engineering-mode/references/physics.md), pass the exact center, basis, cutoff, norm weights, preconditioner, ball, constant bounds and original-equation implication to the reviewer. Recompute if a worker changes the mode partition. Send stronger smoothness and lifespan claims to [regularity estimates](../prove-regularity-estimates/SKILL.md).

## A lost diagonal mode

In ℓ∞ indexed by n ≥ 1 solve dₙuₙ + uₙ² = fₙ. Through N use dₙ = 1, fₙ = 5/16 and ūₙ = 1/4. Beyond N take dₙ = δ, fₙ = 1/n² and ūₙ = 0. With δ ≠ 0 choose A diagonal with entries 1/dₙ. Then Tₙ = (fₙ − uₙ²)/dₙ. The residual bound is 1/(|δ|(N+1)²). Factoring the difference of squares gives q = max(2(1/4 + r), 2r/|δ|) on the entire ball.

Run the [example](scripts/example.py) from this directory with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

At r = 1/8, N = 7 and δ = 1, q = 3/4 and the image radius is at most 7/64. At N = 3 the bound is too wide. With δ = 0 the projected residual is still zero but the proposed inverse is undefined. The script checks the rational inequalities for this family. The infinite tail estimate and fixed point argument above supply the mathematical link.
