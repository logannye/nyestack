---
name: stress-test-generalization
description: Test empirical transfer to new sites, time periods, task families, transformations or mixtures. Identify where a performance claim fails under distribution shift, adaptation or abstention.
---

# Locate the boundary of transfer

Specify what will change after fitting and what must remain true. Name the unit that can arrive independently, the environment, decision, harm, coverage floor and tolerable degradation. Distinguish a fixed predictor from a procedure allowed to adapt. Keep any adaptation data, labels and update costs visible.

## Make failure interpretable

1. Draw the path from the underlying object through acquisition, labeling, sampling and preprocessing. Propose a shortcut and a shift that breaks it while preserving the task. Include a control where the correct answer must change. Separate changes in the input mix from changes in the conditional answer or labeling rule.
2. Define shift families and severities before tuning. Hold whole environments or combinations out of development. Use `audit-data-exposure` for ancestry, near duplicates and feedback. If adaptation is allowed, freeze its rule and replay chronology with the labels available at each decision. Measure forgetting on earlier regimes.
3. Compare the incumbent, candidate and a simple rule on paired cases. Report counts, subgroup losses, calibration, worst supported degradation and abstentions, including costs of fallback. Reweight both systems to the same target mix. If a target group is missing, bound its contribution or mark the target unidentified. A wide uncertainty interval differs from evidence of failure.
4. Find the earliest tested regime where the decision changes. Check for measurement artifacts with `validate-benchmarks`. Use `analyze-research-evidence` for uncertainty across independent environments. Keep exploratory slices separate from a fresh confirmation. Use `develop-learning-theory` for a population guarantee.

State where the decision holds, breaks or remains open, and which new environment would most reduce uncertainty. [WILDS](https://proceedings.mlr.press/v139/koh21a.html) provides examples of naturally occurring shifts.

## A better average with a smaller operating range

Run [the example](scripts/example.py) from this directory with `python3 -IB scripts/example.py`. At site A the incumbent misses 18 of 90 and the candidate 9 of 90. At site B the counts are 1 of 10 and 4 of 10. The candidate wins on the observed mix. With fraction p at B the candidate's excess error under fixed within-site rates is −1/10 + 2p/5. It ties at one quarter and loses above that.

If 10% of the target instead comes from an unseen site with unrestricted binary losses, even retaining the original mix among the other 90% leaves both signs possible. These are sensitivity calculations conditional on observed rates. Sampling error and a changing relationship within each site require separate evidence.
