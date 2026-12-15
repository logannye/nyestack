# Compose reductions without losing the claimed improvement

Write A ≤ B ≤ C in the direction used to solve A with a solver for C. Read the promise forward and the solution backward. For each edge record the instance map, legal adaptive histories, yes and no implications, witness decoder, actual parameter transformation and retained hypotheses. Use [decidability reductions](../../prove-decidability-reductions/SKILL.md) for computable encodings and termination. This worksheet adds resource accounting to those obligations.

| Decision | Evidence to compose | Failure to try |
|---|---|---|
| Fine-grained time | Size and count of subinstances at every scale, preprocessing, amplification and decoding | Many calls use the entire exponent saving. A logarithmic improvement alone gives no fixed power saving. |
| Gap preservation | For a maximization promise, the guaranteed yes minimum and no maximum after mapping | A returned value between the next solver's thresholds leaves the promise. Reverse inequalities for minimization. |
| Parallel computation | Total work, dependent rounds, fan-in and uniform construction of all queries | Adaptive calls cannot all occupy the first round. An exponentially large parallel batch can have small depth. |
| Parameterized time | A computable bound k′ ≤ g(k) independent of n and a polynomial degree independent of k | A bound k′ ≤ k + log n alone cannot justify absorbing an arbitrary f(k′) into the parameter factor. |

For a fixed number of edges let one step on size n ask O(n^q) queries of size O(n^s) in O(n^r) dependent rounds. With child work and depth exponents w and d, and **total** local work and depth exponents a and b, the resulting upper exponents are max(a, q + sw) and max(b, r + sd). Substitute from the last edge back. Require bounds uniform over the promises and an explicit execution schedule for the rounds. Keep parameter factors separately and use a computable monotone majorant of the child cost on [0,g(k)].

For bounded-error subcalls with at most Q actual queries and failure ≤ ε on each correct prefix, the first failure has probability at most Qε by a union bound. Apply this separately at each level including local error. Charge the cost of achieving ε. An exponent alone gives no concrete value of Q.

From the skill directory run the [worksheet](../scripts/reduction_chains.py).

```sh
python3 -IB scripts/reduction_chains.py
```

One call costing O(n^2.9) with quadratic overhead preserves a strict saving over the cubic exponent. Allow O(n^0.1) such calls in a single parallel round and the work estimate becomes cubic, even while the depth estimate stays unchanged. This accounting leaves a faster implementation possible.

The script accepts exact integer, rational or decimal-string exponents for fixed chains, tests the gap inequalities and composes parameter bounds of the form k′ ≤ n^u k^v for n,k ≥ 1. Its numeric checks are conditional on the supplied bounds. They cannot establish the maps, implications, schedules or constants. If two workers supply adjacent edges, independently compare the actual intermediate encoding and gap units before joining them.
