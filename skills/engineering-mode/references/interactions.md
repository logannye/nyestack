# From individual updates to collective behavior

Start with the decision that would change if the summary were wrong. In the example, a reviewer sees only a vote count. Can they use it to predict how soon the group will agree? Give the reviewer a complete model, a time limit and a definition of agreement before they inspect results.

| Question | Guide | Evidence to retain |
|---|---|---|
| Can the observed changes follow the rules? | [Local updates](../../model-agent-interactions/SKILL.md) | Transition weights or a trace and the first incompatible read. |
| Could a signal get there in time? | [Interaction networks](../../analyze-interaction-networks/SKILL.md) | A timed path or the reachable frontier. |
| Does a smaller model preserve the effects of the actions? | [Coarse-graining](../../verify-coarse-graining/SKILL.md) | The state map and quotient or a pair the summary confuses. |
| What happens to the population? | [Collective dynamics](../../analyze-collective-dynamics/SKILL.md) | A fixed observable, action, horizon and event probabilities. |

Load only the guides that own an open question. If different people check these claims, give each the same frozen system and retain the independent observations. Two possible paths can require incompatible schedules. A path alone does not establish delivery. A compatible trace cannot identify the mechanism uniquely. A population can agree on a wrong answer.

## Replay a four-site ring

Run from the repository root with Python 3.10 or later. To use an installed set, set `root` to the directory containing the five installed skills, such as `"$HOME/.agents/skills"` or `"$HOME/.claude/skills"`. Keep them on the same revision.

```sh
root=skills
router="$root/engineering-mode"
python3 -IB "$router/scripts/science.py" network \
  "$router/examples/network.json" "$router/examples/observations.json"
```

In the [plan](../examples/network.json), each site copies its clockwise neighbor. One uniformly chosen site updates per tick, independently. The [requests](../examples/observations.json) ask for recomputation. The state 1100 is integer 12. The following checks share one model.

1. Selecting sites 1 then 0 takes 1100 through 1000 to 0000 with probability 1/16. Information from site 0 could reach site 2 through site 3 in two ticks on a different schedule of draws.
2. Counting ones merges configurations that behave differently. States 3 and 5 both have two ones. In one tick the chance of having a single one is 1/4 from state 3 and 1/2 from state 5. The verified `count` claim explicitly predicts that this reduction fails.
3. Also count disagreeing links including the wraparound. The checker constructs a six-state chain from the sixteen configurations. The unanimous states 0 and 15 map to blocks 0 and 5.
4. Of the sixteen equally likely two-draw histories, two reach unanimity from 1100 and four from 1010. The two transfers recalculate the same probabilities, 1/8 and 1/4, on the smaller chain.

Try three changes on separate copies. Set the partition of `view` to sixteen zeros. All individual checks pass but the transfer fails because the single block mixes unanimous and mixed states. Switch to simultaneous updates and remove `sites` from the trace. The bits rotate and the mixed states never agree. Finally, [repeat the reduction with six sites](../../verify-coarse-graining/references/method.md#challenge-the-reduction). States 5 and 9 now have identical features and different next-block probabilities. Recheck the reduction whenever the rules, population, actions or required observations change.

## Freeze a system

Use the [science input and digest rules](science.md). Each standalone problem has exactly `system` and `claim`, with a separate request `{"recompute":true}`. The checker consumes integer data and exact fraction strings. Each system has integer `version` 1 and one of these kinds.

- **`agents`** supports all four skills. Give one ordered list of distinct zero-based input sites per site in `inputs`, with 1–8 sites in total. A site may read itself. Number states by binary value, site 0 most significant. Each entry of `rules` is a string of 2ᵈ bits for d inputs, indexed by the listed bits from most to least significant. For example `"0011"` copies the first of two inputs. Empty inputs select a constant one-bit rule. Set `schedule` to `"parallel"` for a common snapshot, `"random"` for one independent uniform site per tick, or a permutation of all sites for one in-place sweep per tick. Inspect only tick boundaries. This induces action 0 with zero rewards and labels.
- **`contacts`** supports [timed paths](../../analyze-interaction-networks/references/method.md). Declare nodes and directed events with departure and arrival times. Here a node can store a message. Scheduled agent reads follow their own overwrite rules.
- **`chain`** supports reduction and collective outcomes. Give `scale` from 1 to 1,000,000 and `rows` for 1–256 states. Each state has 1–8 objects with distinct `action` IDs from 0 to 7, integer `reward` of magnitude at most 1,000,000 and nonnegative integer `weights` in destination order summing to scale. Limit the entire chain to 131,072 weights. Give one integer per state in `labels` from 0 to 1,000,000 to preserve required distinctions. A collective event fixes a single action enabled everywhere.

## Check a joint claim

Use `network` with version 1, a single `system` and 1–8 `checks`. Each check has a unique lowercase `id`, `skill` and `claim`. Supply exactly one recomputation request per ID. No check can substitute a different system. Use `bundle` when comparing distinct systems.

To claim that an event survives reduction, add `transfers` with 1–8 distinct pairs of `reduction` and `outcome` IDs. The first must assert an exact partition. The second must specify a collective event. The runner checks that the target includes either every member or no member of each block. It projects the initial state and target through the computed map, keeps the action and horizon fixed and reruns the event on the derived chain. Compare entry by the deadline, presence at the deadline and persistence after first entry. See the [hitting-count theorem and its assumptions](../../verify-coarse-graining/references/method.md#machine-checked-scope).

A verified transfer means the probabilities agree. A false numerical prediction still refutes the overall claim. Missing prerequisites leave transfer unresolved. A split block refutes it even if probabilities happen to agree for one start. Without a transfer, conclusions apply to the separate checks alone. Exit 0 requires all requested checks and transfers to verify. Exit 1 includes a refutation or unresolved work. Exit 2 indicates invalid input or configuration.

Retain the problem, request and report with their recorded hashes. For [claim review](../../audit-paper-claims/references/records.md), copy the two inputs and [study](../examples/network-study.json) into one fresh directory, save the command output there as `report.json` and inspect `network-study.json`. Reopen the review on changed inputs or output. Fingerprints track revisions. They cannot establish that the chosen rules describe a real team.
