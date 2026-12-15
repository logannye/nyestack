---
name: prove-probabilistic-bounds
description: Prove probability inequalities, concentration or limit bounds from a joint law, moment assumptions, mixing rates or couplings. Test how much dependence the conclusion permits.
---

# Determine what the joint law forces

Specify the probability spaces, random variables, event, normalization and class of admissible laws. Write the order of the quantifiers over laws, sample size, threshold and error probability. For a specific conditional calculation use [probabilistic inference](../validate-probabilistic-inference/SKILL.md). For a change of law, martingale or stopping step use [stochastic analysis](../verify-stochastic-analysis/SKILL.md).

1. **Inventory the dependencies.** For every product or repeated conditioning step state the independence, conditional law or mixing inequality it needs. For a coupling verify both marginals and the actual joint event. For a random index check what information its selection reveals.
2. **Derive the bound.** Match moments to the target scale. When using exponential moments retain their domain, signs and integrability. Optimize only over valid parameters. For blocking arguments count discarded observations, within-block dependence, gaps and accumulated coupling error. Compare with the elementary union or moment bound.
3. **Challenge sharpness.** Preserve the given marginals and vary dependence. Check a perfectly aligned family, a sparse tail and a law satisfying just the required order of independence. Compute the event on a candidate extremizer directly. If a sharper estimate fails, locate the precise factorization or bound that broke.
4. **Justify limits.** Record the mode of convergence, dependence of constants and order of all limits. Summability may be needed to upgrade a tail estimate to eventual almost-sure control. Check [uniformity](../prove-uniform-bounds/SKILL.md) before allowing the law or threshold to vary with sample size.

Return the law class, event, proved inequality, range, witness and any unproved limit in the [mathematics workflow](../engineering-mode/references/mathematics.md). If separate workers derive a bound and a construction, independently check every dependence restriction on the construction before claiming equality.

If the argument uses positive probability to establish a good set of seeds, check [deterministic construction](../construct-derandomizations/SKILL.md) before claiming an efficient uniform algorithm.

## A sharp bound for three fair bits

Let X and Y be independent fair bits. Taking Z to be their sum modulo two makes every pair independent. For any fixed pair of bit values there is exactly one compatible triple of even parity, each with probability 1/4. The same argument works for odd parity. Compare these laws with three mutually independent bits.

From this skill directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

The three laws have identical pair tables. The probability of three zeros is 1/4 for even parity, 0 for odd parity and 1/8 under mutual independence. The event is contained in the event that the first two bits vanish, so 1/4 is a sharp upper bound under pairwise independence. Mixing the two parity laws attains every intermediate value.
