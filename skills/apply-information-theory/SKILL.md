---
name: apply-information-theory
description: Derive or challenge a compression rate, channel capacity or limit on what an observation can reveal. Use for entropy, mutual information, KL divergence, data processing and coding arguments.
---

# Determine what the receiver can learn

Start with the receiver's task. Specify the source law, channel, admissible inputs, encoder and decoder. Draw every path to the receiver, including shared randomness, side information and feedback. Record who knows each variable and when. Write the joint law in that order. Keep dependencies across symbols unless the model supplies independence.

## Connect the quantity to the decision

1. **Choose the units and criterion.** Fix the log base, block length and denominator such as bits per source symbol or per channel use. Distinguish fixed length from expected length with a specified framing rule. Set zero error, a maximal or average error budget, or a distortion criterion. Say which limits may be taken.
2. **Justify the inequality.** For a finite source X and side information S, the conditional mutual information gained from Y is H(X | S) − H(X | S,Y). Data processing bounds the gain from a decoded output by this quantity if the output is independent of X given Y and S. Check that condition again after adding any extra inputs. For KL divergence D(P‖Q), take the expectation of log(P/Q) under P. Positive P mass on a Q-null event makes it infinite.
3. **Check both directions.** A converse limits every allowed code. For compression it can give a minimum required rate, for transmission a ceiling. Exhibit a code or an achievability theorem under the same assumptions. For a finite discrete memoryless channel without input constraints, capacity is the maximum mutual information over input laws. A fixed law supplies one value. A vanishing-error theorem alone leaves a specific block length and error target open.
4. **Identify what was estimated.** Separate identities under the population law from fitted models, sample estimates and bounds. Check unseen outcomes, estimator bias and uncertainty under the sampling scheme. Propagate a justified one-sided bound in the direction needed for the conclusion. If the estimate cannot establish that side, leave the claim open.

Return the operational claim, derivation, attainable and excluded rates, remaining gap and the assumption most likely to change the answer. Use `prove-complexity-bounds` to translate an information requirement into computation under a specified access model.

## Can one bit identify a symbol?

Choose a pair S uniformly from {a,b}, {a,c}, {b,c}, then choose X uniformly from that pair. The decoder knows S. Each conditional distribution has two equally likely symbols, so H(X | S) = 1 bit. Require exact recovery in one use with a deterministic fixed-length binary message.

If the encoder sees S, one bit selects the earlier or later member alphabetically. Zero bits fail because both choices occur for every pair.

If the encoder sees only X, any assignment of three symbols to two messages merges two symbols. The decoder can receive precisely that pair as S. Either symbol then produces the same observation. Three distinct messages suffice, so the minimum fixed length is two bits. The conditional entropy stayed constant while the available codes changed.
