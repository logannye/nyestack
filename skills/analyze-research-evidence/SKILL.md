---
name: analyze-research-evidence
description: Interpret scientific results and estimate effects, uncertainty and limits of generalization. Use when weighting, dependence, selection, failed runs or small samples could change a conclusion.
---

# Match the conclusion to the evidence

Recover the study version and the quantity it set out to estimate. State what is fixed and what should generalize. A result for a chosen checkpoint, a fresh training run and a new task family can require three different analyses. Keep unplanned discoveries visible as exploratory findings.

For multiple comparisons or interim decisions, use `control-statistical-error` to replay the full family, including branches that produced no report. Keep the effect estimate separate from rejection of a null.

## Reconstruct the comparison

Recompute the primary quantity from the lowest available observations. Trace assignments through attempts, retries, exclusions and missing outcomes. Count each eligible unit according to the plan. Show denominators, failure rates and the effect of plausible missing outcomes. Preserve training divergence when stability is part of the question. Escalate missing or duplicated units to `reconcile-data`.

Preserve pairing where the design supports it. Separate case, group, task and training variability. For a population of new tasks, resample independently sampled tasks or use an appropriate model of the sampling process. Repeating seeds on the same tasks leaves the number of distinct tasks unchanged. For few independent units, show each contrast and what uncertainty remains. For an exhaustive deterministic calculation, specify bounds and numerical error separately from sampling uncertainty.

## Challenge the inference

- Identify how many candidates, endpoints, stopping opportunities and slices informed selection. Verify any planned adjustments for multiplicity or interim looks. Use `audit-data-exposure` when feedback influenced the next comparison.
- Report effect sizes in meaningful units. Explain the interval method, assumptions and sources of variation covered. Compare the interval with the prespecified decision thresholds. A range spanning material benefit and harm leaves the direction unresolved. Equivalence requires a justified margin and an analysis that supports it.
- Vary consequential assumptions, such as weighting or failure handling. Keep the declared comparison primary. Return its estimate, sensitivity, strongest defensible wording and the observation that would change it.

## Example of opposite answers

On task A, correct answers rise from 56 to 64 out of 80. On B they fall from 16 to 12 out of 20. Pooled accuracy increases from 72% to 76%. With equal task weights, mean accuracy falls from 75% to 70%.

Report a four-point gain for the observed case mix and a five-point loss for the equally weighted tasks. The marginal counts do not reveal which individual answers changed. Obtain paired outcomes before estimating uncertainty from paired differences.
