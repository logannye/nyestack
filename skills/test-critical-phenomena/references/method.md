# Two forecasts for a finite sweep

Freeze the [problem](../examples/problem.json) with exactly `system` and `claim`. Each listed quantity in the system except `kind` uses JSON integers, individually or in arrays. Use exactly the following fields.

| Field | Domain |
|---|---|
| `version`, `kind` | 1 and `sweep` |
| `sizes` | 2–8 strictly increasing sizes from 1 through 1,000,000. Reserve the last. |
| `controls` | 2–9 strictly increasing values from −10,000 through 10,000. Include both signs. Sampling zero is optional. |
| `slopes` | 1–16 distinct values from −10,000 through 10,000 in any order |
| `settle` | Two strictly increasing counts from 0 through 63 of initial ticks to discard at each control |

The [evidence](../examples/evidence.json) contains exactly `forward` and `reverse`. In both arrays, list rows by increasing size. Within each row, list one trace per control in physical sweep order, ascending for forward and descending for reverse. All traces have the same length, at most 64 ticks and strictly longer than the second cutoff. Each tick gives `[clockwise, total]` with integer total from 1 through 1,000,000,000 and integer clockwise from zero through total. Total counts trials and can vary independently of size.

Use `null` for a missing tick. Any missing tick leaves the complete replay unresolved, even during settling. A malformed pair, missing array element or extra field is invalid. Restore the recorded tick at the reported zero-based path and rerun. Keep the original record if the tick is unavailable.

## Selection and scoring

For each direction and cutoff, reverse the control axis of reverse sweeps to align controls. Preserve time order within every trace. Divide the sum of retained clockwise counts by the sum of retained totals at each cell. For example, pooling `[0,90]` and `[1,10]` gives 1/100. Give each resulting size and control cell equal weight.

At control `g`, slope `k` and size `N`, both families predict `(1 + z / (1 + abs(z))) / 2`.

| Family | Argument |
|---|---|
| `smooth` | `z = g * k` |
| `scaling` | `z = g * k * N / min(sizes)` |

For each family, compute the mean squared error over every training cell for each slope. Select the smallest error, breaking ties toward the numerically lower slope. Only then compare the two selected forecasts by mean squared error across controls at the reserved size. Exact equality yields `tie`. All arithmetic uses rational numbers. With only two sizes the curves coincide throughout training. Their different extrapolations depend entirely on the stipulated laws.

Claim exactly `winner` and `robust`. The winner is `smooth`, `scaling` or `tie` for the forward sweep at the short cutoff. The Boolean `robust` is true only when all four comparisons give the same strict winner. Four ties therefore give false. Both fields must match for verification. Either mismatch refutes the claim on complete data.

Inspect `details.protocols` under `forward_short`, `forward_long`, `reverse_short` and `reverse_long`. Each entry reports the cutoff, aligned observations, training errors by slope, selected slopes, reserved forecasts and errors, and the winner. Exact fractions are reduced strings. The top-level `details.reserved` repeats the forward observations at the largest size after the longer cutoff in ascending control order.

With S sizes, G controls, K slopes and T ticks, this costs O(S G (T + K)) rational operations. Each of four comparisons scores both grids over all (S − 1) G training cells and only the selected slopes over G reserved cells. There is no interpolation or fitted critical point.

The pooled denominator is at most 64 × 10⁹ and a forecast denominator is below 3 × 10¹⁴. A squared residual thus has denominator below 10⁵¹. Even multiplying those denominators for all 63 possible training cells and dividing the sum by the cell count keeps both parts of the mean below 3,216 decimal digits, since the mean lies between zero and one.

## Interpretation

The `smooth` label denotes a continuously differentiable crossover with fixed width. The two families test one prescribed size dependence around a fixed center. Neither covers every possible drift, asymmetric response or correction to scaling. The replay checks the supplied counts and selection rule. It cannot establish that the original experiment used the declared geometry, reached equilibrium, kept the largest size blind or sampled independent runs. Agreement across the four protocols measures sensitivity to those choices only. For background see [finite-size scaling at phase transitions](https://journals.aps.org/prb/abstract/10.1103/PhysRevB.30.1477).
