---
name: verify-coarse-graining
description: Decide whether a smaller state description preserves dynamics under allowed interventions. Use for Markov aggregation, lumpability, quotient models or a counterexample to a proposed macroscopic law.
---

# Which distinctions can the model forget?

Name the decision the reduced model will support. Two queues with the same total backlog may respond differently when a worker moves. A summary that predicts one policy's average can fail under the first intervention.

1. **Freeze the detailed system.** Specify the clock, history carried by the state, allowed actions, observations and how each action changes the state. Separate probabilities from adversarial choices. Use [agent interactions](../model-agent-interactions/SKILL.md) for the update rule and [system identification](../identify-system-dynamics/SKILL.md) for uncertainty about that rule.
2. **Define the projection.** List the states merged by each summary. Check that every required label, cost, reward and target event is recoverable. Specify what the controller can see and which actions retain the same meaning. For a static encoding use [representation design](../design-representations/SKILL.md).
3. **Look for a separating experiment.** In each group compare all members under each allowed action. Add the probabilities of landing anywhere in each destination group. A single mismatch rules out a common transition law for that summary across all starting states. Report the pair, action and conflicting outcomes.
4. **Replay the consequence.** If exact, project the initial law and replay a [collective outcome](../analyze-collective-dynamics/SKILL.md) on both models. Otherwise split the conflicting group or retain relevant history. Repeat the full test after a repair. Vary the schedule or system size to find its boundary.

Return the projection, verified quotient or obstruction, preserved observables and scope. For approximate reductions require an error bound for the intended observable and horizon. For repeated changes of physical scale use [renormalization flows](../control-renormalization-flows/SKILL.md).

## Can a vote count predict the next count?

With a matching engineering-mode installation, run from this skill directory

```sh
python3 -IB ../engineering-mode/scripts/science.py verify-coarse-graining examples/problem.json examples/evidence.json
```

The [four-agent example](examples/problem.json) records the number of ones and disagreeing links. The checker reduces sixteen configurations to six states. In a copy set `partition` to `"count"`. Both 0011 and 0101 have two ones, yet the next count is one with probability 1/4 and 1/2 respectively. See the [method and six-agent counterexample](references/method.md).
