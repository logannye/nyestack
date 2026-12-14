---
name: analyze-collective-dynamics
description: Determine whether interacting agents synchronize, fragment, coordinate or solve a task together. Separate first agreement, persistence and independently verified success under the actual update schedule.
---

# What does the population achieve together?

Choose an observable that would change the decision. A team can agree on a wrong answer. A correct minority can be lost before the team delivers anything.

1. **Define the outcome.** Pin membership, initial conditions, clock, sampling rule and deadline. For consensus specify who must agree and on what. For synchronization define phase, distance and tolerance. For fragmentation define the communities and what separates them. Specify whether the property must occur once, hold at the deadline or persist after first entry.
2. **Recover the interactions.** Check the [local update rule](../model-agent-interactions/SKILL.md), [communication opportunities](../analyze-interaction-networks/SKILL.md), common inputs and delays. Compare a simultaneous update with a legal asynchronous order. If summarizing agents, [verify the reduction](../verify-coarse-graining/SKILL.md) for the exact event and interventions.
3. **Challenge the explanation.** Vary the initial arrangement at fixed vote counts. Contrast communication with a common external signal. Check whether the pattern survives a different schedule or population size. For a convergence theorem, state the time limit, connectivity and fairness assumptions, and control trajectories outside the proposed attractor.
4. **Check the task independently.** In collective search, record whether anyone found a valid answer, what the group selected and whether the delivered answer passed an independent check. Hold the search budget fixed when [comparing teams](../evaluate-reasoning-agents/SKILL.md). Treat a team on one task as a unit when members share information.

Return the group outcome, reference for correctness, decisive control, scope of the evidence and open transfer assumptions. Use [computational model verification](../verify-computational-models/SKILL.md) for worst-case reachability over policies, [dynamical analysis](../analyze-dynamical-systems/SKILL.md) for long-time stability and [worker coordination](../coordinate-workers/SKILL.md) for assigning work.

## Does a 2–2 split predict agreement?

From this skill directory with a matching sibling engineering-mode installation, run

```sh
python3 -IB ../engineering-mode/scripts/science.py analyze-collective-dynamics examples/problem.json examples/evidence.json
```

In the [example](examples/problem.json), one agent chosen uniformly under the [random schedule](../engineering-mode/references/interactions.md) copies its clockwise neighbor per tick. Starting from 1100 (state 12), consensus within two ticks has probability 1/8. In a copy change only `claim.initial` to 10 (1010). The checker refutes the same probability and returns 1/4. Switch to `"parallel"` and both mixed patterns rotate without reaching agreement.

See the [event definitions, worked histories and limits](references/method.md) before transferring this result to a different population.
