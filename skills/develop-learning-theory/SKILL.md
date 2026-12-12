---
name: develop-learning-theory
description: Prove or refute learnability, generalization and sample complexity claims. Derive matching bounds or check whether a risk guarantee explains the observed regime.
---

# Find what the learner can guarantee

Write the learning game before choosing a proof. Who chooses the distribution, what does the learner know, and which labeled observations or queries can it obtain? Fix the loss, comparator, hypothesis class, noise, dependence and any shift between training and prediction. State whether the learner must return a member of the class.

## Locate the gap

1. Write the probability statement. For example, one learner must work for every distribution in a family, with excess risk at most ε except with probability δ over training data and learner randomness. Define risk on a fresh draw. Check what changes if the worst case moves inside the expectation or the comparator sees the sample. A guarantee for a fixed predictor needs a selection argument before applying it to a fitted one.
2. Exhibit a learner. Separate approximation error, estimation error and incomplete optimization. If the proof controls empirical versus population risk uniformly, show the step that transfers this to the selected predictor and its comparator. Account for any class, prior or tuning choice learned from the same data.
3. Seek two legal worlds that produce the same observations yet demand different predictions. Bound how often they remain indistinguishable. A lower bound for one optimizer leaves other learners open. Use `apply-information-theory` for limits from noisy observations and `prove-complexity-bounds` for computational restrictions.
4. Compare both bounds and the closest theorem at the same dimension, access, accuracy, confidence and sample size. Show constants and logarithmic gaps. Evaluate the bound against the loss range and a trivial predictor at the motivating scale. Invert it to find where it first becomes informative. A vacuous upper bound leaves learnability open.

Return the quantified result, proof or surviving gap, and the assumption most likely to break it. Use `develop-mathematical-theory` for the underlying lemma and `analyze-research-evidence` for effects estimated from runs.

## The label that may never appear

Let X be a bit with unknown probability p of one. The label is zero at zero and an unknown fixed bit b at one. A randomized learner sees n independent labeled draws and returns a fixed binary classifier. For 0 < ε < 1, how small can the worst-case probability of population error strictly above ε be?

Predict zero at zero. At one, use the first observed label for that input or a single fair coin flip if it never appeared. For p ≤ ε failure is impossible. For p > ε failure probability is (1 − p)ⁿ / 2. On the all-zero sample any learner sees identical data for both bits, so for at least one b it guesses wrong at one with probability at least half. Multiplying by the probability (1 − p)ⁿ of that sample matches the upper bound for p > ε.

Taking the supremum as p decreases toward ε gives (1 − ε)ⁿ / 2. Substituting p = ε into the failure event would give zero. For 0 < δ < 1/2 the least n is the ceiling of log(1/(2δ)) / (−log(1 − ε)). At ε = 1/4 and δ = 1/8, four draws give 81/512 and five give 243/2048. Five is the minimum. One allowed label query at one would remove the obstruction.
