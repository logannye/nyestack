---
name: prove-complexity-bounds
description: Prove a computational upper or lower bound, check optimality or test a hardness reduction. Use when the model of computation, resource budget or class of competing algorithms determines the claim. Check fine-grained, gap, parallel and parameterized reduction chains.
---

# Bound the resources a problem requires

Write the problem before naming the algorithm. Specify the input encoding and size parameters, promise, valid outputs and permitted error. Fix the operations and what they cost. Include preprocessing, advice, precision, parallelism and access to earlier answers wherever these could change the bound.

Use the [computer science guide](../engineering-mode/references/computer-science.md) for specialized arguments. Keep ordinary query budgets here. When a proof splits the input between parties, check [communication](../prove-communication-bounds/SKILL.md). A fast geometric construction must realize [the same valid output](../certify-geometric-realizations/references/construction-cost.md) within budget. For arithmetic, charge [effective bounds and representation](../prove-arithmetic-reductions/references/effective-arithmetic.md).

## Match the quantifiers

An upper bound needs one permitted strategy that works across the claimed inputs. Prove correctness and termination, then count work along the allowed executions. For a worst-case lower bound, take an arbitrary permitted strategy and show why some legal input forces the cost. State the range of sizes and which constants may depend on parameters. Keep expected cost on each input separate from average cost under an input distribution.

- **Indistinguishability.** Find two legal inputs requiring disjoint answers that give the same observations. For adaptive access, prove each answer remains consistent with both completions along the whole transcript.
- **Randomization.** Specify whether the input is fixed before the coins are drawn. A different bad input for each seed can miss a per-input error guarantee. Couple runs on the same coins, or fix one input distribution on which every deterministic strategy within a hard budget has excessive average error. Averaging over coins then gives a fixed input with excessive error. An expected budget needs a separate argument.
- **Reduction.** To transfer hardness from A to B, solve A using a hypothetical solver for B. Verify the promise, answer translation and total error across all calls. Substitute transformed sizes and call counts, including construction and decoding costs. Show the resulting bound contradicts the exact source bound or hypothesis. Label dependence on an unproved hypothesis explicitly.

Compare upper and lower bounds under identical rules. Report the proven interval, any gap and the model change that would invalidate the argument. Use `design-algorithms` to choose an implementation and `apply-information-theory` when the key step bounds information in a transcript.

For a sequence of reductions, use the [composition worksheet](references/reduction-chains.md) to propagate sizes, gaps, query batches, parameter dependence and conditional error. When the solver changes machines, justify the [model simulation](../verify-model-simulations/SKILL.md), including the [quantum access model](../verify-model-simulations/references/quantum-computation.md) where applicable. Check the [recursive construction](../verify-algebraic-algorithms/SKILL.md) before using an exponent from a fixed algebraic identity.

## A sharp query budget

An array of n ≥ 1 bits contains at most one 1. Decide whether it exists by reading individual positions. A deterministic exact algorithm needs n probes in the worst case. On an all-zero run any unread position could hold the 1. Scanning all positions suffices.

Allow error at most 1/3 on each fixed input and cap every run at q probes. On the all-zero input the algorithm answers “absent” with probability at least 2/3. For each such random seed, at least n − q positions went unread. Placing a 1 in any of them preserves every answer and hence the mistaken decision on that seed. Averaged over a uniform position, the error is at least (2/3)(1 − q/n). Some fixed position incurs at least this much error, forcing q ≥ n/2.

Probe ⌈n/2⌉ distinct positions uniformly without replacement. Report “present” on a hit and otherwise with probability 1/3. The false positive probability is 1/3 and the miss probability is at most (1/2)(2/3). This meets the rounded lower bound. If only expected cost matters, guess “present” immediately with probability 1/3 and otherwise use the same sample and report exactly whether it hit. The errors stay the same while expected cost drops to (2/3)⌈n/2⌉ probes.
