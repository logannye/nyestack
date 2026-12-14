# A finite collective event under a fixed action

Use one [shared system](../../engineering-mode/references/interactions.md) of kind `agents` or `chain`. Choose one intervention in advance and describe the event by a set of states. In a reduced model the set must be a union of whole blocks before mapping it to the quotient. A block merging a correct answer with a wrong one cannot support a claim that distinguishes them.

## Specify the claim

Freeze the [problem](../examples/problem.json) with exactly `system` and `claim`. Give the [checker](../scripts/check.py) a separate [request](../examples/evidence.json) containing only `{"recompute":true}`. The program computes all three event probabilities and grades the one requested.

| Claim field | Meaning |
|---|---|
| `initial` | One state index starting at zero. In an agent model read agent 0 as the most significant bit. |
| `targets` | A nonempty list of distinct state indices. Supply all qualifying states. |
| `action` | A single action index enabled at every state, including unreachable states. Use 0 for agents. |
| `horizon` | Number of system ticks from 0 to 128. Only tick boundaries are observed, including time zero. |
| `event` | `hit` for any visit through the deadline, `endpoint` for membership at the deadline, or `persist` for first entry by the deadline followed by uninterrupted membership through it. |
| `probability` | Exact value or inclusive interval such as `{"min":"1/8","max":"1/4"}` within [0,1]. Use [exact rational inputs](../../engineering-mode/references/science.md). For a long horizon, set bounds before replay if the exact value would exceed the input digit limit. |

Persistence concerns the property. A group switching directly from unanimous zero to unanimous one stays unanimous. For an unchanged unanimous answer, check the corresponding singleton target separately. A first entry on the final tick counts for all three events. A path that enters, leaves and returns by the deadline counts for `hit` and `endpoint` alone. A path that never enters satisfies none. At horizon zero, initial membership decides all three events.

## Recount a ring

Index sites 0 through 3 clockwise. From 1100, reaching 0000 in two updates requires site 1 to copy 2 and then 0 to copy 1. Reaching 1111 requires sites 3 then 2 to update. These are the only two successes among 16 equally likely ordered choices. From 1010, the successful orders are (0,2), (2,0), (1,3) and (3,1). A shared initial vote fraction loses the difference.

If an external reference declares 1 correct, only state 15 counts for correct unanimity. From 1100 that probability is 1/16 through tick two. Initial state 0 is unanimously wrong forever under copying. From 0001 a correct proposal is present at time zero, yet updating agent 3 first loses it. A claim about discovery or selection needs its own observable.

## Check the computation

For common denominator D, interpret each transition weight as a number of choices out of D. The total mass at each state after t ticks counts all arriving histories with denominator Dᵗ. A second mass counts histories with no transition out of the target set. Both start at the initial state with mass one. Multiply each mass by the outgoing weight and accumulate at the destination, omitting exits only in the second calculation.

Induction on ticks gives the three probabilities. The full mass inside the target at the deadline gives endpoint membership. The second mass inside gives persistence. The second mass outside consists precisely of histories that never entered, so subtract its probability from one to obtain the hit probability. This gives a useful check on every result, 0 ≤ persist ≤ endpoint ≤ hit ≤ 1.

The checker scans the selected rows once. With S states, E positive transition entries under the fixed action and H ticks, propagation needs O(H(S + E)) integer operations and O(S + E) extra storage. Masses use at most 1 + ⌈H log₂ D⌉ bits. A request above 524,288 edge steps (H × E) returns `unresolved`. A shorter deadline changes the claim. Try a verified reduction that preserves the event instead.

A `verified` result establishes membership in the requested bounds for this finite law. A `refuted` result includes the exact conflicting probability. The calculation assumes the schedule, state and action semantics are valid throughout. Check [simulation fidelity](../../test-simulation-fidelity/SKILL.md) independently. Claims about eventual agreement, arbitrary schedulers or the mechanism causing a pattern need additional evidence.
