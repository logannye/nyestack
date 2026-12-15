---
name: validate-system-one-signals
description: Check what System One outputs measure and how well they work. Use for Jev probabilities, scores and locations, learned features, rankings, embeddings, continuous estimates or revisable events.
---

# Validate a System One signal

Apply `build-with-system-one` first. Name the consumer, output, unit, support, target, time horizon, uncertainty semantics and expected response to missing evidence. Identify the independent reference and the error that would invalidate this use. A typed number alone establishes neither calibration nor utility.

## Separate representation from quality

First enforce the machine contract through the actual adapter with `verify-contracts`. Check shape, keys, range, finiteness, completeness, revision, ordering and the identity of the source. Reject a plausible wrong association, such as two valid readings swapped between records. Test a legitimate reorder with bindings intact. Use `verify-numerics` when conversion or rounding can change a branch.

Then freeze the measurement plan before tuning. Include the incumbent, eligible records, independent labels or downstream targets, split, metrics, failure handling and acceptance criteria. Use `audit-data-exposure` for splits, cutoffs and leakage. Keep related examples together. Analyze withheld cases only after fixing all transformations, model and question versions. Preserve missing predictions and unknown truth in the population report.

| Output | What to test |
|---|---|
| Probability | Define the event precisely. Compare grouped forecasts with observed frequencies, report counts and uncertainty, check calibration by slice and use a proper score such as mean squared probability error for binary outcomes. Check ranking separately. |
| Ordered distribution | Check the legend and direction, expected index, probability on each side of a consequential boundary and ordinal error against labeled levels. Compare equal means with different tails. |
| Candidate ranking | Measure target availability first. Report rank among survivors and success at the requested depth over all eligible queries. Include no-match queries, ties, duplicate IDs and a missing target. |
| Location | Separate detection from localization. Measure false detections on negatives, misses on positives and overlap in a common coordinate system. Test rotations and clipped regions. |
| Vector or learned feature | Check dimensions, normalization, metric, encoder and index compatibility. Measure retrieval or downstream prediction on fixed cases. Compare against a simple baseline and remove the feature to test its contribution. Similarity needs independent calibration before probability use. |
| Continuous estimate or stream | Preserve units and time alignment. Compare signed and absolute error, tails and interval coverage where supplied. Score entire events for misses, false alarms, delay and retractions. Test a stale result after a correction. |

## Challenge what the consumer assumes

For a [Jev Choice](https://docs.typesafe.ai/confidence) over `n > 1` options, confidence is `(n × max_probability − 1) / (n − 1)`. A top probability of 0.75 gives confidence 0.5 with two options. With ten options that same confidence corresponds to 0.55. Treating both fields as independent corroboration double counts one reading. For a Noul, native output is a probability. Track wrapper-derived values separately.

When comparing repeated or batched responses, check selected identities and full distributions, then count changes at the operational cutoffs. Equal peaks can conceal different winners. Consistent predictions can all be wrong. For [feature discovery](https://docs.typesafe.ai/cookbooks/autoresearch_feature_discovery), compare direct prediction, the first feature set and the final set on the same untouched cases. Freeze the fitted combiner with its input definitions.

Deliver the versioned measurement contract, executable boundary checks, validation population, actual denominators, error analysis and limits. If labels or authorized predictions are unavailable, report structural checks and keep empirical claims open. Use `evaluate-system-one-decisions` for the consequences of acting on these measurements.
