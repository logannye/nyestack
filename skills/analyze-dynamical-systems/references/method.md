# Certify a common quadratic Lyapunov function

The trusted problem gives the allowed matrices. The evidence proposes one energy for **all** modes. A numerical solver can search for this matrix. Save a rational candidate and recheck strict inequalities exactly. Use the [runner](../../engineering-mode/scripts/science.py) as in the [guide](../SKILL.md), pinning the trusted problem with `--expect` when replaying a prior study.

| Object | Exact fields |
|---|---|
| Problem | `time` is `"discrete"` or `"continuous"`. `matrices` lists 1–16 square arrays of rows, all with the same dimension 1–8. |
| Evidence | `metric` is one square array P with that dimension. |

Use integers or fraction strings such as `"-1/2"` with positive denominators, at most 32 digits per part. Each matrix must admit a common denominator of at most 32 digits. This bounds growth in exact elimination. The checker uses O(m n³) rational operations on m modes of dimension n, with O(m n²) scalars. Integer costs depend on the coefficients.

## Meaning of the result

For column vectors put V(x) = xᵀPx. The checker requires P symmetric positive definite. For each A form a symmetric energy loss matrix Q.

| Evolution | Q | Identity |
|---|---|---|
| x next = Ax | P − AᵀPA | V(x) − V(Ax) = xᵀQx |
| x′ = Ax | −AᵀP − PA | −dV/dt = xᵀQx |

A real symmetric matrix is positive definite precisely when its first pivot is positive and its Schur complement is positive definite, by completing the square. The checker recurses to dimension zero. Multiplying the pivots gives the determinant. Every Q must pass. For each such matrix the smallest eigenvalue is at least det(Q)/trace(Q)^(n−1) since all other eigenvalues are positive and at most trace(Q). Also V(x) ≤ trace(P) ‖x‖².

Thus `energy_decay_lower` is the minimum over modes of

    δ(A) = det(Q) / (trace(Q)^(n−1) trace(P)).

For `verified`, the reported δ > 0 ensures V(xₖ) ≤ (1−δ)ᵏ V(x₀) for arbitrary discrete switching. For piecewise constant continuous switching with finitely many switches per bounded time interval and no state resets, V(x(t)) ≤ exp(−δt) V(x(0)). The same V applies on both sides of every switch. The rate concerns **energy**. A Euclidean norm bound additionally uses the eigenvalues of P and a square root.

An invalid metric or nonpositive pivot in the loss yields `unresolved`, with a zero-based mode index when applicable. Change the candidate, inspect the mode constraints or attempt a destabilizing trajectory. There is no claim for nonlinear terms, disturbances, affine offsets or coefficient uncertainty without a separate argument.

## A switching failure

Take two discrete maps A = [[0,2],[0,0]] and B = Aᵀ. Each squares to zero. Alternating A and B multiplies the second basis vector by four every two steps. The metrics diag(1,5) for A and diag(5,1) for B work individually. Neither works for the pair. Checking modes with separate energies would miss the failure.
