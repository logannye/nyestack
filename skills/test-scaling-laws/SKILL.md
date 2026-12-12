---
name: test-scaling-laws
description: Test whether a learning curve predicts quality at an unseen scale or supports a compute allocation. Use for extrapolation, saturation, bottlenecks and comparisons of model, data and inference budgets.
---

# Decide how far a scaling prediction travels

Name the target scale, quality measure, incumbent, acceptable forecast error and minimum gain that would justify the expenditure. Distinguish continuing one recipe from predicting the best attainable quality after retuning at each budget.

## Recover the frontier

Record active and total parameters, unique data and repeated exposures, training work, inference effort and evaluation protocol for each run. Mark changes in data mix, schedule horizon or optimizer that coincide with scale. If size and tokens always grow together, limit the forecast to that path. To infer an allocation, compare several size and token combinations at fixed work on either side of the apparent optimum. A winner at the edge leaves the optimum open.

For a frontier, reconstruct the search and selection budget at each scale. Retain failures and charge discarded trials to the search. Evaluate selected recipes independently. A sweep with more trials at larger scales can produce a steeper curve through selection alone.

## Try to break the forecast

1. Reserve a larger scale before fitting or choosing the curve. Keep checkpoints from a single trajectory together. Backtest on smaller scales by repeatedly predicting the next scale from earlier ones. If a result shaped the model choice, reserve fresh evidence with `audit-data-exposure`.
2. Compare a simple extrapolation with plausible alternatives such as a power law with a floor or a change of regime. Inspect signed errors in decision units. Vary the fitted range, weighting and assumed floor. Check whether removing one run moves the predicted crossover past the budget.
3. Freeze forecasts and prediction intervals before revealing the reserved scale. Include run variability, fitting uncertainty and selection where estimable. Show disagreement across models separately. Report held-out errors, the tested range and the remaining extrapolation factor. If credible forecasts imply different actions, identify the cheapest scale where predictions separate beyond noise or withhold the recommendation.

Use `measure-performance` for observed cost and speed and `map-service-capacity` for sustainable load. A forecast grants no spending or scheduling authority.

## Example of an unidentified floor

At work multiples C of 1 and 4, losses are 3 and 1.5. Both `3/√C` and `1 + 2/C` fit exactly. At 64 they predict 0.375 and 1.03125, on opposite sides of a 0.5 target. At 16 they predict 0.75 and 1.125. If a reserved run yields 0.94 against a prespecified absolute tolerance of 0.10, both fail. The slightly closer fit earns no recommendation for 64.
