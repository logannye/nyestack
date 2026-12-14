# Rational certificates for linear programs

The [checker](../scripts/check.py) handles maximization of cᵀx over real x ≥ 0 with Ax ≤ b. The problem has exactly `A` (m rows of n coefficients), `b` (m entries), `c` (n entries) and `claim`. Both dimensions range from 1 to 24. Use integers or signed rational strings such as `"-2/3"` with positive denominators and up to 32 digits per part. The proof applies to those exact coefficients. Interpret an approximation to a measured quantity separately.

| Claim in the problem | Evidence object | Conditions |
|---|---|---|
| `{"optimum":"3/2"}` or another rational value in the same object | `x` of length n and `y` of length m | x ≥ 0, Ax ≤ b, y ≥ 0, Aᵀy ≥ c, cᵀx = bᵀy = claimed value |
| `"infeasible"` | `y` of length m | y ≥ 0, Aᵀy ≥ 0, bᵀy < 0 |
| `"unbounded"` | `x` and `direction` d of length n | x ≥ 0, Ax ≤ b, d ≥ 0, Ad ≤ 0, cᵀd > 0 |

For any feasible point z and dual feasible y, nonnegativity gives cᵀz ≤ yᵀAz ≤ yᵀb. Thus matching bounds certify the optimum. Each valid side may also refute a proposed value on its own. A gap containing the proposed value leaves the claim unresolved. In the infeasible case the same chain would imply 0 ≤ yᵀAz < 0. In the unbounded case x + td remains feasible for every real t ≥ 0 and its value increases without bound. All three checks use O(mn) rational operations. The checker trusts the exact input model and arithmetic implementation.

## Challenge a certificate

- Set the candidate to zero in the [example](../examples/evidence.json). It stays feasible but the gap remains open. Keep the original evidence and lower the first capacity to zero in the problem. The original dual vector now establishes an upper bound of one, refuting 3/2.
- For `{"A":[[1],[-1]],"b":[0,-1],"c":[0],"claim":"infeasible"}`, supply `{"y":[1,1]}`. Raising the first capacity to one restores feasibility and removes the strict contradiction.
- For `{"A":[[-1]],"b":[-1],"c":[2],"claim":"unbounded"}`, supply `{"x":[1],"direction":[1]}`. Changing the starting point to zero invalidates this witness even though the problem remains unbounded.

A valid certificate yields `verified`, a decisive conflicting bound yields `refuted`, and insufficient evidence yields `unresolved`. Malformed inputs fail validation. Use separate evidence for integer or nonlinear constraints, transformations, uniqueness and the actual solution delivered to a consumer.
