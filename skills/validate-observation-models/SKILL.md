---
name: validate-observation-models
description: Predict what a detector or survey would record from a physical source law. Check instrument response, exposure, backgrounds, selection effects, censored events and injection recovery.
---

# Predict the recorded sample

Start with the [measurement assumptions](../audit-physical-assumptions/SKILL.md), units and reference frame. For light arriving from a source, check the [transport calculation](../verify-radiative-transfer/SKILL.md) first. Distinguish what reached the instrument, triggered it, survived reconstruction and entered the published sample.

1. **Specify the record.** Pin source rate and units, exposure map and live time, calibration epoch, measurement errors and cuts in the order applied. Include overlaps, dead time, saturation and any veto based on another channel. A threshold-censored value contributes probability over the censored region. Recover the construction of a published confidence limit before interpreting it as an observation. Missing records may change the sampling denominator.
2. **Normalize the response.** For independent arrivals with at most one recorded bin per arrival, tabulate Rᵢⱼ as the probability that type j enters observed bin i. The missing probability in each column is loss. If one arrival can yield multiple records, replace this model with a multiplicity law. With source rates s, common exposure E and expected recorded background b, the expected counts are E R s + b. Do not apply efficiency again to an already selected catalog. Include calibration and background uncertainty as shared nuisance parameters.
3. **Choose the likelihood.** Independent Poisson bin counts retain information about the rate. Conditional on the total, their multinomial probabilities are proportional to expected counts. A common multiplier of all expected counts cancels, though a known additive background can still constrain the signal scale. If arrivals cluster or interfere, test the joint counting law against timestamps and multiplicities. Stop a conditional analysis when the normalizer vanishes.
4. **Challenge the pipeline.** Inject known sources before the first affected stage, including near threshold and in low exposure regions. Trace successes, migrations, misses and false positives against blank exposures. Use independent calibration data and check uncertainty in recovery by stratum. Preserve blind regions even if a prior fills them in.

For the [physics workflow](../engineering-mode/references/physics.md), give the inverse analyst the versioned response, support, losses, units, bin edges, counts or conditional law and calibration uncertainties. Reopen after any cut or exposure change. Use [inverse bounds](../bound-inverse-problems/SKILL.md) for what can be identified and [probabilistic inference](../validate-probabilistic-inference/SKILL.md) for a posterior under a chosen prior.

## Recover two source types

From this directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

Four expected arrivals of each type with efficiencies 1 and 1/4 give expected detections 4 and 1. The detected fraction of type A is 4/5 while the source fraction is 1/2. The second response hides type B completely. These are exact expectations for a specified response. Actual detector calibration still requires recovery data.
