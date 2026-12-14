# Bound the error in a one-dimensional Dirichlet problem

The [checker](../scripts/check.py) asks whether a **fixed** polynomial v differs by at most the tolerance everywhere on [a,b] from the solution of −u″ = f, u(a) = A, u(b) = B. The solution itself is part of the problem record as a proposed approximation. Keep its bytes and the data under review together. Use the [runner](../../engineering-mode/scripts/science.py) with `--expect` and the independently saved problem hash when refining the evidence.

| Object | Exact fields |
|---|---|
| Problem | `forcing` gives f and `solution` gives v, each a list of 1–17 coefficients in **ascending** powers of x. `domain` is [a,b] with a < b, `boundary` is [A,B], and `tolerance` is nonnegative. |
| Evidence | `splits` lists 0–64 strictly increasing interior points. The checker adds the two endpoints. |

Use integers or rational strings such as `"9/10"` with positive denominators, at most 32 digits per part. Coefficients refer to physical x, even on a shifted interval.

## Derivation

Twice integrating −f and adding an affine function to satisfy both boundary values gives a classical solution. Any two solutions differ by an affine function zero at two distinct points, hence coincide.

The error e = u−v obeys −e″ = f + v″. Compute B₀ = max(|A−v(a)|, |B−v(b)|). To obtain a uniform residual bound R on |f+v″|, evaluate the polynomial by interval Horner steps on each closed cell. Multiplying intervals takes the minimum and maximum of all four endpoint products, then adding the next exact coefficient preserves containment. The maximum absolute endpoint over all resulting intervals works throughout the domain.

For w(x) = B₀ + R(x−a)(b−x)/2, both w+e and w−e are concave and nonnegative at the endpoints. Each lies above its endpoint chord. Thus |e| ≤ w ≤ B₀ + R(b−a)²/8. The power of the interval length matters. Doubling the length quadruples the residual contribution at fixed R.

The checker returns `boundary_error`, `residual_bound`, `stability` and `uniform_bound`. Work is O(s(n+1)) rational operations over s cells and maximum input degree n, with O(n+s) scalars. Integer costs depend on the data.

- `verified` establishes the inclusive tolerance when the upper bound suffices.
- If the bound is too large, the checker evaluates the integrated solution at each subdivision endpoint and midpoint. A violation gives `refuted` with an exact location and error.
- Otherwise `unresolved` keeps the claim open. Try tighter interval subdivision or a different proof. Samples alone cannot clear a universal target.

For f = 2 and both endpoints zero on [0,1], u = x(1−x). The example v = 9u/10 has R = 1/5 and attains the bound 1/40 at the midpoint. If a code supplies only grid values, first justify the reconstructed v and how its error transfers to the actual output. Other operators, boundary types and solution classes require their own stability estimates.

## Verify a relaxation step two ways

For the same example, iterate c next = (c+1)/2 starting from 4/5. The scalar defect c−1 evolves by multiplication by 1/2, so its squared magnitude loses 3/4 per step. This is a one-mode [discrete stability](../../analyze-dynamical-systems/SKILL.md) check with matrix `[["1/2"]]` and metric `[[1]]`. After one step c = 9/10. The [range example](../../certify-numerical-computation/SKILL.md) bounds the shape x(1−x) by 1/4. The product of the absolute defect and this maximum is 1/40, matching the independent error bound above.

When combining reports, verify that the candidate coefficients actually equal the shape coefficients multiplied by this iterate, and check the domain and equation. Independent successful checks can concern different iterates. Substituting the initial 4/5 here leaves the iteration and range certificates intact but doubles the solution error.
