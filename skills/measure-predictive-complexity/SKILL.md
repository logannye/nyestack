---
name: measure-predictive-complexity
description: Determine which observed histories can share a forecast without losing predictive information. Use for finite predictive classes, memory requirements and the effect of changing the observation or forecast horizon.
---

# Which histories predict different futures?

Flip a fair coin at every tick. Now flip it just once and alternate from that first result. Both sources show equally many heads and tails in distribution at each tick. For the first source, one forecast fits both last observations. For the second, seeing the last result tells you the next one. Two forecasts are necessary.

1. **Specify the prediction.** Freeze the process, starting law, observation times, visible labels, history length, forecast horizon and any side information. State the loss. A predictor that must reproduce the full distribution can require distinctions that a predictor of the most likely outcome can discard.
2. **Recover the joint law.** For each history and continuation, sum the probabilities of all compatible hidden paths. Divide by the probability of that history. Exclude histories with zero probability under the model. An unobserved history in a finite sample may still have positive probability. When estimating from data, report support counts, uncertainty and the effect of smoothing. Check the forecast on independent sequences or time blocks that account for overlap.
3. **Group and challenge.** Put histories together exactly when all their continuation probabilities agree. Give two histories, a continuation and its two different probabilities when a split is necessary. Test a longer horizon, a different start and a coarser observation separately. At fixed history length and source, summing over the last future symbol recovers the shorter forecast. A longer horizon can split classes but cannot merge them.
4. **Report the scope.** Give the class count and history masses at the chosen lengths. For an approximate predictor, specify an error budget and check each history against its assigned forecast. Pairwise closeness need not be transitive. A finite partition alone establishes neither an online update rule nor an infinite-history limit.

Use [information theory](../apply-information-theory/SKILL.md) for entropy or coding rates, [probabilistic inference](../validate-probabilistic-inference/SKILL.md) for uncertain conditional laws and [computational bounds](../prove-complexity-bounds/SKILL.md) for algorithmic resources. Compressed length depends on the compressor. This check does not compute Kolmogorov complexity.

## When two states look alike

Run from this directory with the matching sibling installation of `engineering-mode`.

```sh
python3 -IB ../engineering-mode/scripts/science.py measure-predictive-complexity examples/problem.json examples/evidence.json
```

In the [three-state source](examples/problem.json), two states emit 1. The next symbol is 0 with probability zero after 0 and probability 1/2 after 1. The [replay](examples/evidence.json) verifies two classes. In a copy, give each state its own label with `[0,1,2]`. The same claim is now refuted with three classes. See the [exact method](references/method.md) and [linked study](../engineering-mode/references/organization.md).
