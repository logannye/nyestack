---
name: verify-system-viability
description: Find the states from which a controller can maintain acceptable operation indefinitely against every allowed disturbance. Use for viability kernels, safety games, controlled invariance or inevitable failure despite success on a finite horizon.
---

# Can the system stay within bounds indefinitely?

Name the essential variables and the boundary that counts as failure, including equality. A system that can recover after failure may still violate a requirement to avoid it. A controller that halts all work may preserve a queue limit while missing every delivery.

1. **Freeze the game.** State who observes what before acting, which decisions are legal, who moves next and which disturbances can follow. Include inventory in transit, pending commitments, delays and resource depletion. Model a stop or dead end explicitly. Check that acceptable operation excludes trivial shutdown if service must continue.
2. **Find the sustainable region.** Begin with all acceptable states. Retain a state only if some enabled action has a nonempty set of successors entirely inside the previous region. Iterate to equality. For a continuous model, justify the discretization, uncertainty envelope and boundary crossing assumptions before transferring a result.
3. **Supply both sides of the decision.** Give a state-based selector inside the region. Outside it return one opposing successor for each action, with a rank that strictly decreases until failure. Check both certificates against the original transition relation. Inspect the first losing initial state and the earliest commitment that made it unavoidable.
4. **Challenge the information and objective.** Alias two states requiring different actions. Reduce the action set to a fixed law. Include a rare allowed shock and revisit correlated shock sequences. Check deadline, progress and quality requirements separately. A smaller action menu or a longer delay needs a new decision.

Use [regulation](../verify-regulation/SKILL.md) for a finite deadline with limited observations, [robust control](../verify-robust-control/SKILL.md) for a proposed controller and envelope, and [stochastic dynamics](../analyze-stochastic-dynamics/SKILL.md) for probabilities. Hand off the assumptions, viable states, policy, counterexamples and remaining implementation checks.

## Which choice avoids a trap?

Run from this skill directory with engineering-mode installed alongside it.

```sh
python3 -IB ../engineering-mode/scripts/science.py verify-system-viability examples/problem.json examples/evidence.json
```

In the [example](examples/problem.json) only state 0 is viable. Action 1 keeps it there. In a copy start at state 1 instead. The claim fails because both actions admit a reply leading to failure within two ticks. Try the [delayed queue](../engineering-mode/references/resilience.md) for a policy that preserves service under repeated shocks. See the [method](references/method.md) for certificate details and proof scope.
