---
name: design-research-studies
description: Design a computational or empirical study before interpreting results. Choose interventions, controls, sampling units, precision, stopping rules and outcomes that distinguish competing explanations.
---

# Design an experiment that could change the answer

Write the sentence the study could support. Name the population or mathematical regime, the quantity to estimate, the comparator, the direction and size of a meaningful effect, and the decision it would change. If the open problem itself is unsettled, start with `frame-research-questions`.

## Make the explanations disagree

1. Write down the leading explanation and its strongest plausible rival. Predict what each implies under the same conditions. Change one factor that makes the predictions diverge. If all proposed outcomes fit both stories, change the experiment.
2. Include a control that should reveal an effect if the instrument works and one that should remove the proposed cause. Identify confounding changes in information, resources, implementation or selection. Use `challenge-baselines` to establish a credible rival. State the assumptions required for causal interpretation.
3. Specify what varies independently, what to pair or block, and what to randomize or blind. Distinguish a fixed artifact from a procedure that trains and selects one. To estimate the latter, repeat selection inside each appropriate training partition. Reserve independent evaluation with `audit-data-exposure`.
4. Use pilot variation, simulation or defensible bounds to check attainable precision against the meaningful effect. For a deterministic sweep, justify domain coverage and numerical resolution. Narrow the question if the budget cannot distinguish the alternatives.

## Freeze the decision

Before confirmation, record the primary contrast, weighting, uncertainty method, planned comparisons, exclusions, failure handling, stopping rule and resource limit. Sketch the main exhibit with empty cells. Describe what would support, contradict or leave the claim open. Label later changes and preserve the original plan.

Check permissions and oversight before accessing data or starting runs. Use `review-research-ethics` for new or uncertain uses. Hand the versioned plan and applicable limits to `run-experiment-campaigns` when execution is requested.

## Example of an ambiguous gain

A new graph encoder wins after training with random node relabeling. Is its architecture responsible? Train each encoder both with and without relabeling at matched update counts. Hold out whole graphs. Evaluate each graph under several equivalent permutations and check that a deliberately order-sensitive control detects the change. Count graphs as the sampling units when independently drawn.

If both encoders improve equally with augmentation and the gap vanishes under matched training, the original comparison cannot isolate the architecture. A gain confined to the augmented new encoder suggests an interaction worth testing.
