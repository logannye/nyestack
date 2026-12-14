# Interconnection and resilience

A review team can empty its queue today and still be unable to keep up. Ask three separate questions. Can it ever catch up? Can the current admission rule prevent overflow indefinitely? Could another rule do so without shutting down?

| Decision | Guide | Check |
|---|---|---|
| Do signals and delayed work define one system? | [Composition](../../compose-dynamical-systems/SKILL.md) | Resolve simultaneous equations and reconcile every stock with its boundary flows. |
| What follows from a fixed random law? | [Stochastic dynamics](../../analyze-stochastic-dynamics/SKILL.md) | Separate transient behavior, recurrence, equilibrium and eventual passage. |
| What spread from a local shock? | [Cascades](../../trace-cascades/SKILL.md) | Reconstruct activation waves and distinguish them from a shared shock. |
| Which states can stay within bounds? | [Viability](../../verify-system-viability/SKILL.md) | Construct a policy on the viable region and opposing replies everywhere else. |

Use the [science runner](science.md) for individual checks. Use `bundle` to compare separately specified problems. Use `resilience` below when one delayed review queue must supply all four checks. Freeze the input and request before inspecting results.

## Run the delayed review example

From the repository root with Python 3.10 or newer, run

```sh
root=skills
router="$root/engineering-mode"
python3 -IB "$router/scripts/science.py" resilience \
  "$router/examples/resilience.json" "$router/examples/recompute.json"
```

For installed skills set `root` to `"$HOME/.agents/skills"` or `"$HOME/.claude/skills"` and rerun the remaining lines. Keep the five guides and their scripts on the same revision.

The [plan](../examples/resilience.json) starts with one task waiting and two in transit. At each tick the controller observes both counts and admits new tasks. Those tasks arrive **next tick**. One shared shock determines capacity. Previously admitted tasks arrive and the reviewer processes as many tasks as possible. A tick ending with more than two waiting tasks enters an absorbing overflow state. The limit applies only to waiting work after service.

| Shock | Probability | Activated losses | Service capacity |
|---|---|---|---|
| Normal | 9/10 | None | 4 |
| Local disruption | 1/10 | 0, then 1, then 2 | 1 |

Each tick starts with fresh seeds. Shocks are independent across ticks. Within a tick, three losses can share one cause. With q waiting, d in transit, admission u and service s, the next counts are q + d − s and u. The total changes by u − s even on the transition to overflow. The composition checker verifies each branch before assigning its destination.

### Interpret the result

- With action 1, two tasks enter transit each tick. A normal first tick empties the waiting queue. After one disruption the queue holds two waiting and two in transit. A normal second tick clears it and another disruption causes overflow. The chance of ever clearing is 9/10 + (1/10)(9/10) = **99/100**.
- A clear queue still has two tasks in transit. Three consecutive disruptions suffice to overflow from there. Under the stated independent law, the chance of avoiding such a run forever is zero. The exact chain reports eventual overflow probability **1** and mean time **1,100 ticks** from this initial state.
- Two disruptions defeat action 1 from the original start. Selecting action 0 immediately puts only one new task in transit each tick. After the first tick at most two wait. From then on even the reduced capacity can handle the arrivals.

### Try to break the conclusion

Use separate copies. Add `"contract":{"min_clear":"19/20"}` at the top level. The contract requires both that minimum chance of clearing and indefinite containment under the **same fixed action**. All component predictions still verify. The contract fails because a different admission policy supplies the safety guarantee. To test the neighboring success case keep the contract, change the claim to action 0, `clear` to `"1"`, `overflow` to `"0"` and `fixed` to true. Rerun the entire study.

Raise the third threshold from 2 to 3. The shock now activates only 0 and 1, leaving capacity 2. The old claim fails. Check the new probabilities before revising the record. As another control, seed all three losses at once and compare activation waves with the original. Equal capacity loss can arise from different mechanisms.

## Input and report contract

The [request](../examples/recompute.json) must be exactly `{"recompute":true}`. The plan contains integer `version` 1, a `system`, a `claim` and optionally the fixed-action `contract` above. It cannot supply its own transition table, policy or post-shock capacity.

- Use system version 1 and kind `"review"`. Enter integer `capacity` from 0 to 1,000,000 and waiting `limit` from 0 to 7. The list `admit` holds 1–4 choices of 0–6 tasks. Give `initial` as [waiting, in transit], each nonnegative and at most the limit and the maximum admission respectively.
- Give 1–8 positive `thresholds` and a directed `weights` matrix in the [cascade format](../../trace-cascades/references/method.md). Include an integer `loss` per node from 0 to 1,000,000. List 1–8 `shocks`, each with distinct seed indices in `seeds` and a positive integer `weight` up to 125,000. Normalize by total weight. Subtract each active loss once and floor capacity at zero.
- The claim gives the zero-based `action`, one predicted `active` set per shock in order, exact eventual probabilities `clear` and `overflow`, and Booleans `fixed` and `adaptive` for indefinite containment with that action and with the full menu. Clearing includes time zero and ignores work in transit. Adaptive choices use the complete current state before the next shock. Both games include every positive-weight successor.
- With width one plus the largest admission, encode states by waiting × width + in transit. Index (limit + 1) × width denotes overflow. Each transition contributes its shock weight to the destination. The report retains the [chain](interactions.md), initial branches and a digest of all branches in state, action and shock order. Each branch records these indices, service, resulting stocks and destination. Both probability checks and both safety checks must share the chain.
- `verified` means every prediction and any requested contract held. Inspect the predicted values, including negative ones. A refutation or unresolved check exits 1. Invalid data and installation errors exit 2. For [claim tracking](../../audit-paper-claims/references/records.md), copy the plan, request and [study](../examples/resilience-study.json) together and save the successful output as `report.json`. Reopen affected claims after any change.

The study is a finite example. Persistent damage, hidden workload, correlated shocks over time or service deadlines require different models. Use [simulation fidelity](../../test-simulation-fidelity/SKILL.md) to challenge assumptions against real observations and [capacity analysis](../../map-service-capacity/SKILL.md) to measure a deployed service.
