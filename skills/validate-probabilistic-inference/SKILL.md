---
name: validate-probabilistic-inference
description: Validate posterior and predictive approximations for a decision. Use for conditioning errors, sampler diagnostics, variational uncertainty and simulation-based calibration.
---

# Check the uncertainty that changes the action

Write down the joint model, the observations available at decision time, the conditional distribution required and the quantity used to act. Identify the prior, likelihood, selection process and support. Trace which latent variables are integrated out, shared or drawn afresh. Predicting another observation in a known group can require a different integral from predicting a new group. Fix the loss, action threshold, tie rule and tolerable error.

## Separate three questions

1. **Does the computation target the stated conditional law?** Enumerate a small case independently or use an analytic reference. Perturb an informative observation and check the direction and size of the update. Compare joint events, tails and expected losses. Check normalization, transformations and impossible observations. For variational fits, vary the family and initialization against the reference. A stable objective can coexist with missing dependence.
2. **Does the approximation recover it reliably?** Start chains in separated plausible regions. Inspect traces, mode occupancy, divergences where relevant, [rank-normalized split R-hat and bulk and tail effective sample sizes](https://arxiv.org/abs/1903.08008). Estimate Monte Carlo error for the actual decision quantity. Chains can all miss a mode. For simulation-based calibration, simulate parameters and data from the joint model, refit and rank the generating value among independent posterior draws. Randomize ties, address draw dependence and include [data-dependent test quantities](https://pmc.ncbi.nlm.nih.gov/articles/PMC12490788/). Retain failed fits and quantify finite simulation uncertainty.
3. **Does the model predict the intended population?** Check prior and posterior predictive discrepancies, then evaluate held-out predictions at the intended time horizon and grouping. Compare calibration, discrimination and a proper score against a simple forecast. Inspect consequential subgroups and sensitivity to plausible priors and likelihoods. Simulations from the fitted model cannot establish real-world adequacy.

Report computational error, model sensitivity and empirical support separately. Show which actions change across credible alternatives. If uncertainty straddles the cutoff, leave the decision unresolved or use the agreed fallback. Use `verify-numerics` for rounding near the threshold and `analyze-research-evidence` for uncertainty across cases.

## A forecast that ignores every observation

Let a hidden bit be fair. Given the bit, independent readings X and Y each copy it with probability 9/10. Observe X and act when the probability of Y = 1 is at least 3/4.

A broken sampler always draws fresh fair bits. Across simulations, the hidden bit and these draws are independent fair bits. The hidden bit’s rank with randomized ties is therefore uniform. Even the constant forecast 1/2 is calibrated overall because half the future readings are ones.

Condition on X = 1. Bayes’ rule gives posterior mass 9/10 on bit one. The forecast is (9/10)² + (1/10)² = 41/50, which triggers action. At X = 0 it falls to 9/50. The broken forecast never acts. Count matches to X. The generating bit matches with probability 9/10, a fresh prior draw with probability 1/2. A correct posterior draw restores 9/10. This check detects the missing update even when the pooled rank check passes.
