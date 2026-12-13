---
name: establish-continuum-limits
description: Establish convergence under refinement or find the missing estimate. Use for Cauchy bounds, compactness, shared subsequences, uniqueness across regulator choices and exchange of limits.
---

# What survives refinement?

Start with a quantity a second calculation could compare. State which regulator goes away, in what order, and in what sense the observable should converge. Preserve the first obstruction alongside any conditional result.

1. **Compare the same objects.** Fix the [physical trajectory](../calibrate-lattice-models/SKILL.md), common space, topology and maps from each resolution. Record how physical units, test functions, states and normalizations travel. Charge projection and matching errors in the final norm.
2. **Establish existence.** Derive a Cauchy estimate in a complete space, or prove relative compactness and extract one subsequence for all required readings. For an infinite hierarchy explain how to pass from a countable set to the whole domain. Check the [uniform estimates](../prove-uniform-bounds/SKILL.md) at every scale.
3. **Test uniqueness and content.** Separate convergence along one refinement from agreement of all allowed refinements. Try a second branch and a probe that distinguishes the proposed limit from zero or a trivial theory. State which properties of the hierarchy still need [reconstruction](../check-field-reconstruction/SKILL.md).
4. Report the limiting object or enclosure, common hypotheses, first conflict and remaining steps. Justify each interchange of limits or keep the stated order.

## Try a conditional enclosure

From this directory run the [checker](scripts/limit.py) on the [three iterates](examples/example.json) with Python 3.10 or newer.

```sh
python3 -IB scripts/limit.py examples/example.json
```

Expect `conditional_cauchy` with interval \([47/192,55/192]\). Remove `increments` from a copy and repeat. The same readings give `inconclusive`. See the [method and input format](references/method.md) for the all-level proof behind the example, a conflicting observation and a test of branch agreement.

See the [Lean proof](references/Tail.lean) and the [three-state example](../engineering-mode/references/physics-limits.md) for the scope of the formal results.
