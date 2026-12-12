---
name: study-training-dynamics
description: Check the objective and updates of a distributed, accumulated or resumed training run. Investigate why an optimizer, schedule or parameterization changes learning, stability or generalization.
---

# Explain a change in training

State the intended objective, the unit receiving equal weight and the clock driving the schedule. A token, sequence and optimizer step can each receive different weights in the same run.

## Establish what actually trained

1. Reconstruct one effective batch from sample IDs, masks and weights across ranks and accumulation steps. Include uneven lengths and a partial final batch. For a global weighted mean with fixed weights, sum weighted gradients and divide by total weight across the whole update. Account for any averaging the collective already performs. Check the specified behavior at zero weight.
2. Compare a tiny independent serial calculation with the real training path on those inputs. Control stochastic draws and batch-dependent operations. Trace loss sums, denominators, gradients before and after unscaling and clipping, optimizer state and actual parameter changes. Check which counters advance on a skipped update. Set tolerances with `verify-numerics` where precision or reduction order matters.
3. For a resumed run, compare uninterrupted training with a restart through the real loader at a supported checkpoint boundary. Check the next samples, random draws, pending gradients if applicable, optimizer moments, loss scale, schedule and several updates under the promised replay semantics.

Route missing or repeated examples to `reconcile-data`. If either comparison fails, report the first mismatch and suspend attribution to the learning rule.

## Separate the explanations

Derive the update on a tractable problem. Does a larger stable learning rate reflect better conditioning or simply smaller updates? On a quadratic with steep and shallow axes, a constant multiplier on the final update should disappear under reciprocal learning rate adjustment. A preconditioner can change the relative progress along the two axes. Start with both coordinates nonzero and track each separately.

Branch real runs from the same checkpoint, specifying how new optimizer state starts. Match initial relative update sizes and clipping behavior, then vary batch size. Predict where the advantage should disappear. Track layerwise update ratios, gradient noise and clipping frequency around the predicted transition.

Use paired fresh runs to test whether the effect survives from initialization. Give each method credible tuning with `challenge-baselines`. Compare at equal work, retain divergence and report the range tested. Use `measure-performance` for elapsed time to target and `develop-mathematical-theory` for a convergence proof.

## Example of a reversed update

One rank has one valid token with scalar gradient +2. Another has three with gradient −1 each. Averaging rank means gives +0.5. The intended token mean is −0.25. Plain gradient descent steps in opposite directions. Repartition the same four tokens evenly and both calculations give −0.25. A balanced smoke test misses the error.
