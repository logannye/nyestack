---
name: study-observer-effects
description: Determine how measuring, ranking or disclosing a score changes behavior, who gets observed next and how the rule itself evolves. Compare hidden and public feedback with an independent outcome.
---

# What changes once people can see the score?

A dashboard can improve even as the service deteriorates. Start by asking what an observer would have seen on the same workload if the dashboard had stayed private.

1. **Draw one round.** Specify the eligible population, what gets sampled, who sees each measurement and when, the responses available, the rule for the next round and the delay until outcomes arrive. Include abstentions, exits and repeated participants. Record whether the scorer can act on its own measurement.
2. **Freeze the comparison.** Separate changes due to collecting data, publishing the result, rewarding it and selecting the next sample. Use matched clocks, initial state and outside inputs. Compare no measurement, measurement kept private and disclosure when those interventions are feasible. A hidden score can still affect resource allocation. State which channel each control removes.
3. **Keep an independent target.** Fix its direction, unit, denominator, horizon and missingness rule before observing the run. Collect it outside the response and tuning process. [Trace exposure](../audit-data-exposure/SKILL.md) through dashboards, aggregate feedback and prior rounds. [Check score validity](../validate-benchmarks/SKILL.md) separately. If access is unknown, preserve the descriptive comparison and leave independence open.
4. **Replay the feedback.** Compare the first response, transient losses, cycles and fixed points under each regime. Separate reachable behavior from alternatives at other starts. Test whether the same proxy improvement survives a frozen population, unchanged sampling, a delayed announcement and an independent remeasurement. Use [strategic interactions](../analyze-strategic-interactions/SKILL.md) for profitable deviations and [evolutionary dynamics](../study-evolutionary-dynamics/SKILL.md) for replacement.
5. **Bound the conclusion.** Return the first discrepancy, its time, who is missing, the path back into the next decision and a control that could falsify the mechanism. Check [study permissions](../review-research-ethics/SKILL.md) before changing a live evaluation. Estimating what disclosure caused in a real population needs a [causal design](../identify-causal-effects/SKILL.md) that handles anticipation and spillover.

## When does the dashboard mislead us?

With a matching sibling engineering-mode installation, run from this directory

```sh
python3 -IB ../engineering-mode/scripts/science.py study-observer-effects examples/problem.json examples/evidence.json
```

In this [finite example](examples/problem.json), hiding the rule leads to a fixed point. Showing it produces a two-cycle. On the first transition the proxy rises from 2 to 8 as the [audit outcome](examples/evidence.json) falls from 5 to 1. Replace the last audit value with 5 in a copy. The same path now refutes a strict loss. See the [method](references/method.md) and [linked evaluation study](../engineering-mode/references/adaptation.md).
