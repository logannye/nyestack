# Local rules and traces

Freeze the [binary agent system](../../engineering-mode/references/interactions.md) and one claim. Supply exactly `{"recompute":true}` as evidence. Use the [science command](../../engineering-mode/references/science.md). Treat the original record as an input obtained independently of the investigator.

## One transition distribution

A claim such as `{"state":12,"weights":[0,0,0,0,0,0,0,0,1,0,0,0,2,1,0,0]}` gives the full next-state law for the [four-agent example](../examples/problem.json). Each state index names a binary configuration. Include every destination, even those with zero weight. Use relative integer weights from 0 to 1,000,000 with positive total.

The checker enumerates one outcome for each equally likely site, or one for a deterministic tick. It compares probabilities by integer cross multiplication. States 8 and 13 each receive one of four outcomes. Two distinct site choices leave state 12 unchanged. Equal weighting of distinct destinations would be wrong. A refutation reports the first disagreeing destination and exact fractions.

## Consecutive observations

A claim `{"states":[12,8,0],"legal":true}` asks whether the path has positive probability conditional on its initial state. Supply 2–129 consecutive tick boundaries, including the initial state. An optional `"sites":[1,0]` on random schedules records the selected site for every tick. All observations are frozen in the claim. Set `legal` to false to assert impossibility. An impossible path supplies the first offending tick, observed and allowed successor states. Invalid data, including an invalid later site, fail before evaluation.

Without site observations, sum over all compatible choices at each tick. With observed sites, count only the named draw. The reported probability then describes the joint sequence of site draws and state observations. For instance, 12 → 12 has probability 1/2 without a site record and 1/4 with site 0 specified. The tick probabilities multiply because the current state and an independent draw determine the next state. A deterministic sweep has no intermediate observations here.

The trace checker takes at most 128 steps, each constructing a row over at most 256 states. Internal event uncertainty, common noise and unobserved memory can invalidate this law. A legal trace establishes compatibility. It cannot establish how often an external simulator selects each event or identify a unique causal mechanism.

For an impossible transition, `reads` shows the site, ordered input sites, the binary input encoded as an integer table index and the resulting bit. Decode the index with one bit per input, including leading zeros. For an unrecorded random site these are alternatives. For a sweep they are sequential decisions, and for a parallel update they all use the same snapshot.
