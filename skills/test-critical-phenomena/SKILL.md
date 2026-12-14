---
name: test-critical-phenomena
description: Test whether an apparent threshold sharpens with system size. Compare finite-size scaling with a steep smooth crossover and check for hysteresis, metastability and incomplete settling.
---

# Does a larger system sharpen the threshold?

A jump between adjacent samples can arise when the control grid skips over a narrow crossover. Ask where competing explanations predict measurably different outcomes as the system grows.

1. **Define one family of systems.** Specify the order parameter, normalization, control variable and size measure. Distinguish linear extent from site count. Hold geometry, boundary conditions, density, update schedule and time units fixed where possible. Record which quantities change with size.
2. **Resolve the transition region.** Pick a window and spacing in physical units that can reveal rounding. Freeze how to measure a width, slope or peak location and how to handle peaks at the edge of the window. Include a steep size-independent control. If both rivals appear as one jump, refine the grid on development runs before freezing it.
3. **Separate size from time.** Save trajectories from contrasting initial states, sweep in both directions and repeat at a slower rate or longer dwell time. Compare relaxation times, switching events, distributions and residence times. A branch that persists through the observation window could reflect slow escape. Report what happens to the branch gap with longer settling.
4. **Test a forecast.** Reserve the largest size, including every direction, restart and derived statistic. [Check for earlier exposure](../audit-data-exposure/SKILL.md). Fit competing curves on smaller sizes. Freeze their forecasts, uncertainty, residual tolerances and exclusion rules before opening the reserved runs. Repeat the full selection for each planned sensitivity check. Count independent runs or blocks and preserve dependence along each sweep.
5. **State what survived.** Give the size range, errors for both rivals, protocol disagreements and the smallest new observation that could separate them. Both forecasts can miss badly. A finite ranking alone leaves a singular limit, transition order and universality class open.

Use [scaling laws](../test-scaling-laws/SKILL.md) for forecasting quality at a larger learning budget. For a mathematical limit, distinguish [uniform estimates](../prove-uniform-bounds/SKILL.md), [error growth under renormalization](../control-renormalization-flows/SKILL.md) and [convergence across refinements](../establish-continuum-limits/SKILL.md).

## Replay a steep crossover

Run from this directory with a matching sibling installation of engineering-mode.

```sh
python3 -IB ../engineering-mode/scripts/science.py test-critical-phenomena examples/problem.json examples/evidence.json
```

The [recorded fractions](examples/evidence.json) climb from 1/10 to 9/10 at every size. The fixed curve predicts the reserved observations exactly. Its rival predicts 1/34 and 33/34 at the endpoints. In a copy, replace only the reserved reverse row with three ticks each of `[33,34]`, `[17,34]` and `[1,34]` in that order. The primary winner stays the same, but both reverse comparisons now favor sharpening and refute the [robustness claim](examples/problem.json).

See the [method](references/method.md) for the exact comparison and the [linked study](../engineering-mode/references/organization.md) for how the reserved observations enter another check.
