---
name: verify-regulation
description: Decide whether any regulator can keep essential variables within limits given the observations, memory and actions available by each deadline. Use for requisite variety, sensor sufficiency and impossibility under partial observation.
---

# Can any regulator succeed?

Start from the consequence of a missed decision. Fix the variable and its acceptable range, the deadline and the disturbances that must be tolerated. Specify whether the guarantee covers every run, a probability or an average. For expected value under a particular policy use [sequential decisions](../evaluate-sequential-decisions/SKILL.md).

1. **Reconstruct the information available before action.** List measurements, their timestamps, actuator limits, earlier actions and retained memory. Exclude future data and privileged simulator state. Ask [which dynamics fit the observations](../identify-system-dynamics/SKILL.md) when the model itself is uncertain.
2. **Try to defeat every action.** Group situations that look identical to the regulator. For one decision, intersect the sets of acceptable actions across each whole group. Three sets can intersect in pairs while sharing no common action. Distinguish a state with no adequate actuator from several states needing incompatible responses.
3. **Carry history forward.** For each common action, include all possible successors, then split by the next observation. Require a successful continuation for every resulting group. A remembered observation may distinguish situations that a current reading merges. Recheck the claim with a delayed signal or a lost memory update.
4. **Explain the smallest useful change.** Show a policy and an obstruction under a weaker design. Try a more informative measurement at the same bandwidth, an earlier measurement, extra memory or a wider action range. For a minimum communication rate use [information theory](../apply-information-theory/SKILL.md). Justify both necessity and sufficiency.

Report the exact horizon, uncertainty, policy class, decisive group and feasible response or impossibility witness. Check the observation and action mapping against the application. For a specific feedback law, hand off to [controller design](../design-feedback-control/SKILL.md) and [robust control](../verify-robust-control/SKILL.md).

## Dispatch a spare worker

Coding and review each have a dedicated worker. One extra worker can serve either queue. Each worker completes one ready task this slot. The four possible loads in order are (2,0), (0,2), (2,1) and (1,2). The sensor tells the dispatcher whether the total is two or three.

Run from this directory with a matching engineering-mode installation.

```sh
python3 -IB ../engineering-mode/scripts/science.py verify-regulation examples/problem.json examples/evidence.json
```

The [problem](examples/problem.json) claims impossibility. The checker verifies that claim. The first two states look identical and require opposite actions. Change the first four entries of `observe` to `[0,1,0,1]` to signal which queue needs help. The old claim is now refuted. Change `possible` to true and replay to verify the repair.

See the [certificate guide](references/method.md) for the transition encoding, finite games, one-step linear menus and limits on transfer.
