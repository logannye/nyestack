# What can a sensor tell us about a moving population?

A sensor reports whether a participant is at site zero on a three-site ring. Its output predicts something about the next tick. Can the same data reveal the steady circulation through adjacent pairs of readings?

## Reproduce the study

From the repository root or the parent of an installed skills directory, run

```sh
python3 -IB skills/engineering-mode/scripts/science.py organization \
  skills/engineering-mode/examples/organization.json skills/engineering-mode/examples/sweeps.json
```

The [plan](../examples/organization.json) fixes the sweep, calibration point, interaction, sensor, forecast windows and four claims. The [constructed runs](../examples/sweeps.json) contain counts in both sweep directions. The [runner](science.md) can check trusted digests for both files. For a new experiment, freeze the grid, geometry, window choices, rivals, intervention and sensor requirement before collecting the reserved runs. Keep the last size out of development and [audit exposure](../../audit-data-exposure/SKILL.md).

| Step | Result in this example |
|---|---|
| [Compare size dependence](../../test-critical-phenomena/SKILL.md) | Fit two slope grids at sizes 4 and 8. At size 16 the fixed-width crossover has mean squared error 0 and the sharpening law has 3/200. Both sweep directions and both settling windows give the same winner. |
| [Challenge the interaction](../../test-emergent-mechanisms/SKILL.md) | Two participants agree with probability 13/16. Removing copying lowers agreement to 5/8 while preserving individual activity. Restoration recovers 13/16. A shared input gives exactly the same observational law. Flipping the first choice with inputs fixed predicts agreement 11/16 for copying and 3/16 for the rival. |
| [Measure predictive memory](../../measure-predictive-complexity/SKILL.md) | After label 0 the next label is always 1. After label 1 the chance of 0 is 1/2. These two one-symbol histories therefore require distinct forecasts. |
| [Check currents](../../analyze-nonequilibrium-systems/SKILL.md) | Each site has stationary mass 1/3. Forward mass 1/4 less reverse mass 1/12 gives clockwise current 1/6 per edge. Each direction between the observed labels carries 1/3. The observed net current is zero. |

The size comparison tests finite predictions. Its winner cannot establish a singular limit. Both mechanisms can produce the pattern. Without a measured intervention the real mechanism remains open. A count of finite forecasts cannot determine infinite-time memory or whether the labels form a Markov chain.

## Test the sensor requirement

Add `"contract": {"min_classes": 2, "min_current": "1/6"}` at the top level in a copy of the plan. Every local claim still verifies. The combined result is `refuted` because the largest absolute **observed** pair current is zero. This is a limitation of any stationary binary observation under ordinary one-step reversal. The [cut theorem](../../analyze-nonequilibrium-systems/references/Currents.lean) proves the cancellation for integer edge weights after clearing the common probability denominator.

Keep the requirement fixed. Change only `system.symbols` to `[0, 1, 2]` and update the two corresponding predictions to `claim.prediction.classes = 3` and `claim.currents.visible = true`. The new sensor passes at equality. The transition probabilities, independent inputs and sweep results remain unchanged. Raising the requirement to 1/4 fails again. To test a rival mechanism, use the individual intervention checker with a separately recorded flip measurement.

## How the calculations connect

- Version 1 uses kind `ring`. Use exactly the example fields. The nested [sweep design and evidence](../../test-critical-phenomena/references/method.md) specify a sequence of population sizes and a common control grid. Size counts participants in a modeled ensemble, while each participant moves on three sites. Counts describe trials and can have a different denominator.
- Choose an actual control value in the grid. At that control, pool the clockwise counts and trials from the longest-settled forward trace at the reserved size. The example yields p = 3/4. This is a descriptive calibration after comparison. Downstream calculations condition on p as an exact parameter. They provide no independent confirmation on fresh runs.
- Each tick uses fresh independent inputs. Participant A steps clockwise with probability p and counterclockwise otherwise. Participant B copies A with probability `coupling`, otherwise drawing independently at the same rate. Both `coupling` and the agreement `threshold` are rational probabilities. Test the three [mechanism flags](../../test-emergent-mechanisms/references/method.md) under the original inputs. The rival reads A's private drive in place of A's choice. The ring follows A in the unperturbed system.
- Start A uniformly. Site i moves to i + 1 or i − 1 modulo three. Assign one sensor label to each site, numbered consecutively from zero. Use positive integer `history` and `horizon` with sum at most six. The runner reconstructs consecutive label masses by weighting each forecast by its history probability. These must equal the directly projected stationary pairs, including at longer windows.
- The optional contract requires at least the declared positive class count and a largest absolute observed pair current meeting a positive floor at most one. The threshold uses the measured labels. Hidden currents cannot satisfy it. A contradictory claim still blocks the study even if the sensor passes. A missing tick leaves calibration unresolved. Recover the original run or register a new study.

Use [research history](../../audit-paper-claims/references/history.md) with [the study record](../examples/organization-study.json), both input files and the JSON result saved as `report.json`. Preserve the original study when testing a revised sensor. Use the four standalone checkers for different models and `bundle` for independent statements that do not share this calibration.
