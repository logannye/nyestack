# Exact controlled aggregation

## Replay contract

Use a frozen [interaction system](../../engineering-mode/references/interactions.md), either `agents` or `chain`. The [checker](../scripts/check.py) takes a claim with exactly `partition` and `exact`. The only [evidence](../examples/evidence.json) is `{"recompute":true}`. A worker cannot supply a smaller population or replace the transition law.

- For either system supply one block ID per state in index order. Use consecutive integers starting at zero, with every block occupied. For example, `[1,1,0]` merges the first two states. Block order is yours.
- For agents, `"count"` groups binary configurations by number of ones. `"count-links"` also counts indices i whose bit differs from the bit at (i + 1) modulo the number of agents. This feature uses the given index order even on a different interaction graph. It counts the wraparound comparison and counts both directed comparisons for a two-site ring. Block IDs follow lexicographic order of the distinct feature tuples.
- `exact: true` asserts that the partition preserves labels, action menus, immediate rewards and transition probabilities into every block under every enabled action. Use `false` to assert a failure of that property. Both values require a full model. All declared states count, including states unreachable from a particular start.

Inspect `details.exact` even on a verified result. A verified negative claim identifies a failed reduction. The report includes `partition` expanded over all states, `blocks` as a count, and for a named partition the `features` indexed by block. On success `quotient` is a chain system with action rows sorted by ID. On failure `witness` names the two state indices, shared block, mismatch kind and both values. A reward discrepancy includes the action. A mass discrepancy adds the action, destination block, integer weights, common scale and exact probabilities.

A valid bounded instance is decidable. Missing evidence or malformed inputs give an input error. A missing report leaves the reduction unverified.

## What equality buys

Let g map a state to a block. For every state x, enabled action a and destination block D, form the integer sum

```text
W(x,a,D) = sum of weight(x,a,y) over y with g(y) = D.
```

All rows use the same denominator. Within each block, compare the labels, enabled actions, per-action rewards and vectors W against the first member. Equality with one representative implies pairwise equality. Then choosing that member's label, actions, rewards and sums gives a well-defined quotient. Each successor contributes to exactly one block, so every quotient row keeps its original total. With S states, at most A actions per state and B blocks, the comparison takes O(A S²) time on dense bounded rows and O(S + A B²) additional storage including the quotient.

Condition on any history of blocks and actions under a policy using that history. Whatever the conditional law over the current block's members, the next block probabilities for the same action coincide. Their mixture is the quotient row. Starting with the original initial mass summed into each block, induction preserves finite block trajectories, labels and rewards under the same policy. Conversely, taking each member as a point start exposes any mismatch in a required quantity. A conflicting pair can still behave identically for a particular initial mixture or policy.

Before using the result, ensure that each event of interest is a union of blocks. A single block can preserve the trivial label in an agent model while losing the distinction between unanimous and mixed configurations. For a chain, encode any required state distinction in the labels or separately test that the partition retains it. Check the policy's information rights independently. A controller acting on hidden individual identities may make choices the reduced policy cannot reproduce. The checker presumes the declared Markov law, action semantics and timing. It does not infer them from data.

## Challenge the reduction

In the four-agent example the quotient blocks in order represent (ones, disagreeing links) equal to (0,0), (1,2), (2,2), (2,4), (3,2), (4,0). For consensus project the original states 0 and 15 onto blocks 0 and 5. Distinguish reaching either block from reaching the correct answer.

Expand the ring to six sites in a copy by setting `inputs` to `[[1],[2],[3],[4],[5],[0]]` and `rules` to six copies of `"01"`. Keep `schedule` set to `"random"`. States 5 (000101) and 9 (001001) both give (2,4). Only 000101 can reach (3,2) in one tick, by updating the fifth site to form 000111. The conflicting probabilities are 1/6 and zero. Recheck any proposed refinement on all states.

A separate action control uses three states. Merge states 0 and 1 with identical labels and zero rewards. Let action 0 hold all states fixed. The merge works for that action. Give states 0 and 1 a second action that holds 0 fixed but sends 1 to state 2. The same merge now fails. Omitting the intervention changes the scientific question.

## Machine-checked scope

[Projection.preserve](Projection.lean) proves equality of finite hitting counts for every horizon and starting state. Fix one action and expand each integer row into a list with one destination per equally likely draw. Assume equal counts into each block after projection and identical target membership under the map. Induction on the horizon gives equal counts, including hits at time zero. With a common positive row length m and independent uniform draws, divide both counts by m raised to the horizon to obtain the probabilities.

The [shared replay](../../engineering-mode/references/interactions.md) checks those row and membership conditions on finite tables. The proof covers the recurrence. The Python parser, state encoding, table construction, other event definitions and correspondence to external systems need separate checks. The repository tests compare Lean, direct enumeration and both CLI models on the four-site example.
