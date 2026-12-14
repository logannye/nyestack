# Exact long-run checks for a finite chain

The [checker](../scripts/check.py) uses the [shared agent or chain format](../../engineering-mode/references/interactions.md#freeze-a-system). Freeze a [problem](../examples/problem.json) with exactly `system` and `claim`. Supply a separate [request](../examples/evidence.json) containing only `{"recompute":true}`. Use the [science runner](../../engineering-mode/references/science.md) and its rational input limits. Each query selects one fixed action enabled in every state. For agents choose action 0. Keep the law fixed indefinitely, with fresh independent draws conditional on the current state.

## Choose one claim

| Example | Proposition |
|---|---|
| `{"action":0,"unique":false}` | The chain has more than one stationary distribution. Set true to assert uniqueness. |
| `{"action":0,"converges":true}` | From **every** initial state the law at tick t converges to the same distribution as t grows. |
| `{"action":0,"stationary":[0,"1/3","2/3"]}` | These nonnegative masses in state order sum to one and remain unchanged after one tick. |
| `{"action":0,"initial":0,"targets":[1],"hit":"2/3"}` | The probability of ever reaching the indicated set is exactly 2/3, including tick zero. |

Use zero-based state indices and a nonempty list of distinct targets. A malformed law, unavailable action or invalid probability is an input error. A valid model with more than 64 states returns `unresolved`. To use a smaller chain, [verify the reduction](../../verify-coarse-graining/SKILL.md) and the event separately. A quotient preserving a hit event can still collapse two absorbing classes into one or erase a period. Recheck each long-run property on its own terms.

Read `status` against the polarity of the submitted claim. Every resolved report gives the fixed action, closed `classes` with sorted `states` and `period`, and the actual `unique` and `converges` flags. The inventory includes all closed classes of the original chain. A hit query also reports their zero-based indices in `reachable_classes` for classes reachable from the initial state if the process continues even after a hit. Stationarity returns the one-step `image` and a Boolean `stationary`. First passage returns the actual `hit` probability and the unconditional mean `mean_ticks`, with `"infinite"` when any positive probability of never arriving remains.

## Check recurrence and convergence

Follow every positive edge from each state i. If every state reachable from i can return to i, they communicate with one another and none can leave. These are exactly the closed classes. Report each once from its smallest state. Outside the closed classes there is a positive path to some closed class. Finiteness gives a common positive lower bound on the probability of entering one within the next n steps from any transient state, where n is the state count. Repeatedly applying this bound shows transient mass vanishes.

Within a closed class take shortest path distances d from a root. Compute the greatest common divisor of all d(u) + 1 − d(v) over positive edges u → v. It divides every cycle length by telescoping. Conversely, follow either a shortest path to v or a shortest path to u and the edge to v, then the same path back to the root. The difference of the two return lengths is the edge term. Hence the period divides every term.

Each finite irreducible class has one stationary probability distribution. Mixtures across closed classes are stationary, and stationary mass outside these classes is zero. Global uniqueness therefore requires exactly one closed class. A common limiting law from every start also requires that class to have period one. For a candidate row vector p compute pP directly and compare all coordinates. For instance, swapping two states every tick preserves equal masses and has period two. A point mass alternates, so a stationary start alone cannot test convergence.

## Solve first passage

Set h = 1 on the target T and h = 0 wherever T is unreachable. The remaining set U contains no closed class avoiding both boundaries. Its probability of remaining inside decays at least geometrically over blocks of n steps by the same finite-path argument. This also ensures the linear system has a unique solution.

With integer weights W and common denominator D, solve two equations sharing the same left side by exact rational elimination.

- (D I − Wᵤᵤ) h = Wᵤₜ 1 gives the hit probability on U.
- (D I − Wᵤᵤ) t = D 1 gives the mean time to **either** boundary on U.

Recheck both residuals against the original rows. The second solution gives the mean time to the target only where h = 1. Starting inside T gives probability one and time zero even when the next step must leave. In the example h₀ = 1/2 + h₀/4. The result is 2/3 with infinite mean time to success. Changing the targets to [1, 2] makes absorption certain with mean 4/3 ticks.

Beyond input validation, n states require O(n³) arithmetic operations and O(n²) stored numbers in the dense case. Rational operation costs grow with numerator and denominator size. The method assumes the supplied stochastic model. It provides no sampling error bound, mixing rate, rare-event estimator or guarantee under adaptive changes to that model.
