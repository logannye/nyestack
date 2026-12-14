# Exact nominal output feedback

The [checker](../scripts/check.py) uses the discrete linear variant of the [shared system](../../engineering-mode/references/cybernetics.md). Both modes require exactly `{"recompute":true}` as evidence. The checker derives its answer from the controller-owned problem. Quantities are exact rationals. The nominal equations set the reference, measurement error and process disturbance to zero, with no clipping. The box radii and action limits remain in the system for separate checks.

## Construct a static gain

Use `{"mode":"synthesize","target":[["1/2"]],"feasible":true}` for a scalar example. Supply the target n × n state update and a Boolean feasibility claim. Synthesis requires zero delay. It asks whether **some** rational matrix K realizes the entire target F under u = −K Cx. It ignores the recorded gain when solving. Use synthesis alone, then pin the selected K and use verify mode for a shared loop replay. A target can be feasible even if it is unstable.

Expand BKC = A − F as Hk = b with rows indexed by (i,j) and columns by (a,b′), both in row-major order. Each coefficient is B[i,a] C[b′,j]. Every gain corresponds to one vector k, and every vector reshapes to a gain. Eliminate the augmented matrix [H | b | I] over the rationals.

- On success, free variables are set to zero. Substitute the returned `gain` in the original matrix equation and compare every entry against F. Other solutions can have different command costs.
- On inconsistency, `weights` gives a row combination w with wH = 0 and `residual` = wb ≠ 0. The checker recomputes both on the original equations. Multiplying any proposed solution by w would equate zero to this nonzero number.
- An opposite feasibility claim is refuted. A certificate that fails its independent check leaves the question unresolved. Infeasibility applies only to the specified static realization. Another map, controller memory or sensor can change the answer.

At most 36 equations and 36 gain entries require at most 36 pivots on rows of at most 73 entries. The search covers rational gains without limiting their magnitude. Check whether the result fits the shared input bounds and implementation precision before freezing it. Rounding changes the law.

## Verify the frozen law

Use `{"mode":"verify","target":[["1/2"]]}`. This claim requires both exact target equality and strict nominal decay to zero for every initial state. For delay zero the matrix is A − BKC. For one tick use state (x[t], x[t−1]) and the full 2n × 2n target

```text
[ A   −BKC ]
[ I      0 ]
```

The report returns the actual `matrix`, `matches_target`, the monic `characteristic` coefficients in descending order and `stable`. Check the first two separately from decay. A map with the desired eigenvalues can still mix the wrong state coordinates.

The checker forms det(zI − F) by the Faddeev–LeVerrier recurrence. Start with D₀ = I. For j from 1 to the dimension, take cⱼ = −tr(FDⱼ₋₁)/j and Dⱼ = FDⱼ₋₁ + cⱼI. These are Newton's identities for the coefficients of the characteristic polynomial, using traces of matrix powers. The matrix dimension is at most 12. Each coefficient takes one matrix product.

A finite homogeneous linear iteration decays for every initial state precisely when every root lies strictly inside the unit circle. In Jordan form, each block then contributes only polynomial factors times a decaying exponential, or vanishes after finitely many steps. Any root of modulus at least one supplies a nondecaying mode.

For a real polynomial p of degree d, let a be the leading coefficient, b the constant term and q(z) = zᵈp(1/z). If |b| ≥ |a| the product of root magnitudes is at least one. Otherwise reduce to (ap − bq)/z. The numerator has zero constant term and nonzero leading coefficient a² − b². A unit-circle root of p survives the reduction. Away from such roots, |bq| < |ap| on the unit circle. Rouché's theorem gives ap and the numerator the same number of roots inside. Dividing by z removes exactly one interior root. Thus strict stability holds precisely when the reduced polynomial passes the same test. Integer normalization preserves roots. Each step drops one degree. Equality always fails strict decay, even if the orbit stays bounded.

The result concerns a fixed sample clock and exact linear dynamics. Delay jitter, disturbances, saturation, transient peaks, observer error, tracking offsets and physical validity require additional evidence. Carry the actual frozen K into the robustness check. A synthesis result alone supplies no such link.
