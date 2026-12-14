---
name: verify-robust-control
description: Check whether a specified feedback law respects state and command limits under disturbances, uncertainty, noise, switching or delays. Use design-feedback-control to construct a controller.
---

# Check the operating envelope

Write the promise with units and quantifiers. For which initial histories, plant variations, disturbances, sensor errors and controller modes must which outputs remain within limits, and for how long? Separate hard containment from acceptable average cost, nominal stability and eventual recovery.

1. **Reconstruct the actual loop.** Trace a sensor timestamp to the command taking effect. Include estimator and integrator memory, hold intervals, packet loss, resets, dead bands, rate limits and saturation where present. Account for the same noise source wherever it reappears. A command that would be clipped already violates a promise that the actuator never saturates.
2. **Specify uncertainty before testing.** Justify bounds against independent measurements or a stated model. Distinguish fixed unknowns from arbitrary switching, correlated inputs from independent choices and bounded errors from probabilistic tails. A failure of an outer approximation needs a witness in the original domain.
3. **Choose the proof for the promise.** Show initial inclusion and successor containment for an invariant set. For gain bounds specify the input and output norms, horizon and initial energy. For interacting loops check the premises of any small-gain or passivity argument at the actual ports. For sampled systems check between samples if continuous limits matter.
4. **Try to falsify the result.** Attack the weakest face, change the feedback delay, and replay the first violation through the original equations. Separate a failed sufficient test from an achievable violation. Check finite precision with `verify-numerics` and implementation agreement with `test-simulation-fidelity` before transferring the result.

Report the permitted region, controller, worst input and margin per critical limit. Reopen the claim if sensing, timing, uncertainty or control changes. Use `analyze-dynamical-systems` to establish attraction and `verify-regulation` for the existence of *any* admissible strategy.

## Try a delayed reading

With a matching sibling `engineering-mode`, run from this directory.

```sh
python3 -IB ../engineering-mode/scripts/science.py verify-robust-control examples/problem.json examples/evidence.json
```

The [example](examples/problem.json) keeps the next magnitude at most 15/8 against a limit of 2. Change `delay` to 1 in a copy. Opposite signs of the current and previous states now admit an immediate failure. Inspect the returned corner and substitute it in the [equations](references/method.md).
