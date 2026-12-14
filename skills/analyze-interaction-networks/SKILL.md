---
name: analyze-interaction-networks
description: Determine who can reach whom through directed, temporal or group interactions. Check contact order, signal deadlines, changing topology and whether a network projection invents an opportunity to communicate.
---

# Can the signal arrive in time?

Start with one signal, its origin, a receiver and a decision deadline. State whether you need a possible route, guaranteed delivery or a measured effect on behavior.

1. **Recover the connections.** Specify nodes, information direction, membership, layers and what each edge permits. Preserve time, duration, delay, weight and access conditions. For a joint interaction, test whether replacing it with pairwise links would let a participant act without the required group.
2. **Trace the clock.** Order reads, writes and message arrivals. State how long information can wait, what survives an overwrite and how simultaneous events resolve. Compute the first arrival or the complete reachable frontier by the deadline. Recheck the path against the original events.
3. **Challenge the structure.** Keep the static links and change event order. Compare with a network preserving relevant degree, activity, timing and resource constraints. For adaptive wiring, separate changes to links from changes in agent behavior. State what the comparison randomizes and what it holds fixed.
4. **Check the interpretation.** A path establishes an opportunity. To claim transmission, inspect actual messages or vary the source while holding other inputs and the schedule fixed. Check for a shared external signal. Use [protocol verification](../verify-protocol/SKILL.md) for guarantees under loss and retries, and [collective dynamics](../analyze-collective-dynamics/SKILL.md) for population outcomes.

Report the source, target, clock, earliest path or obstruction, missing events, alternative explanation and smallest change that would alter the answer.

## Reverse two contacts

From this skill directory with a matching sibling engineering-mode installation run

```sh
python3 -IB ../engineering-mode/scripts/science.py analyze-interaction-networks examples/problem.json examples/evidence.json
```

The [problem](examples/problem.json) has a static route from 0 to 1 to 2. Agent 1 sends before receiving. The [replay](examples/evidence.json) verifies that no path arrives by tick 3. Replace the events with `[[0,1,0,1],[1,2,2,3]]`. The original claim is now refuted. Set `possible` to true and replay the corrected claim.

See [the method](references/method.md) for timed contacts, local rule dependencies, update schedules and limitations.
