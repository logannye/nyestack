---
name: evaluate-system-one-decisions
description: Evaluate application decisions driven by Jev or other System One models. Use for action thresholds, escalation, review capacity, drift, model changes and adoption against an incumbent.
---

# Evaluate decisions and their consequences

Apply `build-with-system-one` first. Use `validate-system-one-signals` for the measurement itself. This guide checks what happened after the application consumed it, including when a vector, ranking or event feeds an action policy.

Start with the action a user will experience. Write down the cost of a wrong action, a missed action, a deferral, and unavailable evidence. Name the incumbent, the eligible population, and the condition for promotion. Keep the incumbent if results are inconclusive. A well-formed answer can still be wrong.

## Freeze the comparison

1. Give each eligible case an ID before collecting predictions. Label from independent evidence, specify the time at which it was available, and record disagreement or indeterminate truth separately. Use `audit-data-exposure` for splits and leakage. Group related records and reserve the final set before editing questions, features or thresholds. If test inputs must stay unseen, withhold their text and derived features too.
2. Freeze the baseline, candidate and action policy. Record model ID requested and returned, SDK or transport version, state builder, source selection, criteria including their order, and policy revision. Replay authorized recorded answers to test the reducer. To evaluate new wording or a new model, obtain fresh predictions for those inputs in an authorized environment. Reusing old answers cannot test a new question.
3. Probe each boundary. Include valid examples, near misses, missing evidence, none-of-the-above cases, contradictory source material and realistic distractors. Permute Choice alternatives with their semantic IDs intact. Preserve the order of Score levels. Compare independent wording variants on identical state. Repetition measures stability, and consistent errors can still be costly. See TypeSafe's [known limitations](https://docs.typesafe.ai/model-jaggedness) and [Choice consistency study](https://docs.typesafe.ai/cookbooks/consistency_choice_cookbook).

## Measure the action on the entire population

Record which gates ran, what was proposed and which effect or fallback was actually observed for each intake ID. Reconcile required checks against eligible cases before computing conditional success rates. Report an offered route, a completed action and a useful partial result separately. Include unserved, delayed and repeatedly delivered cases. Count a retry once per intended outcome and check the destination for duplicated effects.

| Output | Compare against independent truth |
|---|---|
| Noul | Define the exact positive event. Check probability calibration, discrimination and false actions on both sides of the chosen thresholds. |
| Choice | Check whether the correct candidate was offered, then per-class confusion, top-choice accuracy and calibration of the probability of the actionable option. Report failure to retrieve separately. |
| Score | Check agreement with human rubric levels, ordinal error and the resulting action. For a threshold on a specific level or above, sum the corresponding probability mass. The expected level can hide two opposing peaks. |
| Box | On an authorized prototype, evaluate target presence separately from localization. For labeled positives compare overlap with annotated boxes, including difficult crops and orientations. Count misses and false localizations on negatives. A plausible rectangle does not establish presence. |
| Ranking, vector or stream | Record which retrieval, threshold or event triggered the action. Check outcomes after lost targets, stale results, retractions and missed deadlines. Use the policy's real units. |

Treat probability as a forecast for a named event. On held-out cases, compare groups of similar forecasts with the observed fraction positive, show the sample count, and include uncertainty and important slices. For a binary event, the Brier score is the mean squared difference between the probability and the label. Use class-sensitive and action-level metrics alongside it. TypeSafe's [confidence guide](https://docs.typesafe.ai/confidence) explains why a Choice confidence threshold is not independent evidence and why a Score's level distribution matters.

Tune action thresholds on development data. Then freeze them and compare both policies on the same held-out IDs. Report eligible cases, missing labels, missing or invalid answers, automated positives and negatives, review volume, reviewer capacity, and costly errors. Include coverage alongside conditional accuracy, along with latency, calls, tokens and cost per correctly resolved case where relevant. If zero errors were seen, report the denominator and uncertainty. Do not transfer a cookbook threshold, accuracy, or latency result to a different workload.

The optional [offline scorer](scripts/score_binary.py) summarizes one binary policy from saved probabilities. Supply one nonblank case ID per line in an independently frozen manifest, and one JSON object per line with `id`, boolean `label`, and `p` in [0, 1] or `null` for an unavailable prediction. For paired comparisons, pass the same independent label file to both runs using `--truth`, with one `{"id":"case-1","label":true}` object per line. The scorer rejects mismatched IDs, duplicate fields, and disagreement with those frozen labels. An IDs-only run does not check label drift. The tool uses inclusive low and high thresholds and reports the middle band for review. Supply your own thresholds, run the command from this skill's directory, and keep cases without a reference label in the broader population report.

```sh
python3 scripts/score_binary.py expected-ids.txt predictions.jsonl --truth labels.jsonl --low 0.2 --high 0.9
```

## Decide and preserve the evidence

Apply `verify-contracts` to the deterministic policy. Test equality and both sides of each threshold, partial answers, timeouts and stale evidence. Challenge a high-confidence request above a verified account balance and admit an otherwise identical eligible one. A checker can agree with every model label and still miss a business rule. For interleaved effects, use `verify-protocol` and inspect the real destination.

Examine paired held-out differences with uncertainty at the relevant sampling unit. If a better average hides a worse critical slice or excessive review load, surface that trade-off. Distinguish correctness of code, observed model quality, and permission to deploy.

Keep a versioned decision record with authorized replay inputs or references, metrics, failed cases, rollback target and triggers for re-evaluation. Monitor action coverage, abstentions, missing predictions, and delayed adjudicated outcomes by slice. Shadow evaluation can establish behavior before enabling effects. When no labeled or live evidence exists, return the offline results and the exact open release gate.
