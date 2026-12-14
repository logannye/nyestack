---
name: trace-cascades
description: Reconstruct how failures, congestion or adoption spread across dependencies. Check threshold crossings, shared shocks, overload propagation and whether an intervention interrupts the cascade.
---

# What made the effect spread?

Define the outcome that would change the decision. A service losing capacity can force work onto its neighbors. The same neighbors might instead have lost capacity together because they share a resource.

1. **Freeze the mechanism.** Record the initiating changes, background conditions, directed dependencies and available capacity. Give each weight and threshold a unit. Specify when new effects can propagate, whether exposure persists, and how recovery or reassignment changes the next step. Use [interaction networks](../analyze-interaction-networks/SKILL.md) for paths and [system composition](../compose-dynamical-systems/SKILL.md) for balances and delays.
2. **Replay the order.** Start with the external shocks. At each step show which earlier sources jointly suffice, which nodes remain below threshold, and where a proposed history first disagrees. Check for repeated counting of the same exposure, an unseeded cycle or a hidden common input. A path alone gives no lower bound on exposure.
3. **Compare explanations.** Hold the initial shock fixed and vary one threshold or link. Separately apply a common shock and compare timing as well as final extent. For a claimed necessary contributor, remove it and replay the entire process. Seek independent timing or intervention evidence before [inferring a causal effect](../identify-causal-effects/SKILL.md).
4. **Test the interruption.** Check what still fails, where the load goes and whether the intervention is feasible. For a minimum intervention seek a [matching lower bound](../certify-optimization/SKILL.md) or [exhaustive coverage](../verify-exhaustive-search/SKILL.md). Use [viability](../verify-system-viability/SKILL.md) for continued operation through repeated shocks.

Return the frozen model, activation order, shortfalls, rival explanation, intervention and limits. If failures heal, retries recur or load redistributes, specify the evolving state and [verify its transitions](../verify-computational-models/SKILL.md). The checker below covers progressive activation with fixed weights.

## Which reachable node stays inactive?

With a matching sibling engineering-mode installation, run from this directory

```sh
python3 -IB ../engineering-mode/scripts/science.py trace-cascades examples/problem.json examples/evidence.json
```

In the [example](examples/problem.json), node 0 activates nodes 1 and 2. Their combined weight reaches node 3's threshold of 3. Node 4 receives only 1 of the required 2. Raise node 3's threshold to 4 in a copy and the original claim fails. See the [method and common shock control](references/method.md) and the [shared resilience study](../engineering-mode/references/resilience.md).
