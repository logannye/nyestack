# Enclose a rational function on a closed interval

Use Python 3.10+ and the [runner](../../engineering-mode/scripts/science.py) as in the [guide](../SKILL.md). Supply a trusted problem and a proposed subdivision as separate JSON objects. Keep the original problem hash independently and use `--expect` to guard against input drift.

| Object | Exact fields |
|---|---|
| Problem | `numerator`, `denominator` are lists of 1–17 coefficients in **ascending** powers of x. `domain` is [a,b] with a < b. `range` is the requested closed [L,H] with L ≤ H. |
| Evidence | `splits` is a strictly increasing list of 0–64 interior points. The checker adds both domain endpoints. |

Use integers or fraction strings such as `"-7/8"` with positive denominators, at most 32 digits per part. The claim requires Q(x) ≠ 0 and L ≤ P(x)/Q(x) ≤ H at **every real x** in [a,b].

## Why the enclosure holds

On one cell [a,b], put x = a(1−t)+bt, 0 ≤ t ≤ 1. Pad P and Q to the same degree n and expand in the basis B(i,n) = binom(n,i) tⁱ (1−t)^(n−i). These weights are nonnegative and sum to one.

Starting at the leading coefficient, each Horner step multiplies the current polynomial by x and adds the next coefficient c. If the current row is u of degree d−1, the new row has entries

    v[i] = c + ((d−i) a u[i] + i b u[i−1]) / d.

Missing entries are zero. The factors follow by multiplying a basis element by 1−t or t and taking the ratio of binomial coefficients. The update is exact even when degrees differ. On s cells the work is O(s(n+1)²) rational operations with O(s+n) additional scalars, excluding integer bit costs.

Let p and q be the resulting rows. If all q[i] are strictly of one sign, the denominator has that sign throughout the cell. The quotient is a convex combination of p[i]/q[i] with weights q[i]B(i,n)/Q(x). Their minimum and maximum therefore enclose every function value, even with a negative denominator. The union of the closed cells covers the requested interval.

## Read the decision

- `verified` returns the hull of all cell enclosures. The computed endpoints need not be attainable.
- `refuted` records an exact violation or zero denominator at a tested endpoint or midpoint, or a cell whose endpoint denominators have opposite signs. Continuity forces a zero in that cell.
- `unresolved` identifies a cell whose coefficients could not exclude a pole or certify the target. Refine that subdivision. A failed sufficient test alone cannot refute the claim.

For example, P = Q = x²+1 on [−1,1] has quotient one. The denominator row [2,0,2] fails the strict sign test. Splitting at zero succeeds. For P = Q = x on the same domain, the origin refutes definedness despite the formal cancellation.

These are exact calculations for the supplied rationals. The caller still needs a justified mapping from a physical model, truncation, numerical code or measured inputs to these polynomials.
