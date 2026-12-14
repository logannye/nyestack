---
name: model-agent-interactions
description: Specify local rules and reconstruct global transitions in an agent-based model, cellular automaton or interacting population. Use when event order, hidden information or scheduling could explain an apparent collective pattern.
---

# Reconstruct one tick from local decisions

Start at the first update that would distinguish the proposed mechanism from its strongest rival. Freeze the population, environment, local state and shared resources. Record which inputs each participant can see and when.

1. **Specify each decision.** List private memory, ordered inputs, choice rule, random draws and externally supplied data. Include the rule for conflicts, arrivals and departures. Exclude future information and simulator-only state. A [possible communication route](../analyze-interaction-networks/SKILL.md) alone does not show that a particular message arrived.
2. **Fix the clock.** Separate simultaneous reads with a common commit, in-place sweeps, and a single random participant per tick. Record whether draws use replacement and whether their streams are shared. Compare equal amounts of simulated work when comparing schedules. For implementation interleavings use [protocol verification](../verify-protocol/SKILL.md).
3. **Reconstruct a small population.** Predict a transition without the simulator. Enumerate admissible updates and retain multiplicity when different choices give the same state. Check a frozen trace, then hold the rules fixed and change the schedule. Identify the first disputed read, write or missing observation.
4. **Challenge the mechanism.** Relabel sites and their input positions together. Try an inactive rule, common external forcing and disconnected groups. Check whether a plausible implementation change alone creates the macroscopic pattern. Use [simulation fidelity](../test-simulation-fidelity/SKILL.md) for claims about the actual process.

Hand off the model, event semantics, distribution or conflicting tick and remaining uncertainty. Check a proposed summary with [coarse-graining](../verify-coarse-graining/SKILL.md). Test a population outcome with [collective dynamics](../analyze-collective-dynamics/SKILL.md).

## Which history could have happened?

With engineering-mode alongside this directory, run

```sh
python3 -IB ../engineering-mode/scripts/science.py model-agent-interactions examples/problem.json examples/evidence.json
```

In the [ring](examples/problem.json), every site copies its clockwise neighbor. Updating site 1 and then site 0 yields 1100 → 1000 → 0000. The probability is 1/16. Change the schedule to `"parallel"` and replay. All four bits now rotate, so the first transition fails. See the [method](references/method.md) for the exact row and trace checks and [shared study](../engineering-mode/references/interactions.md) for the collective result.
