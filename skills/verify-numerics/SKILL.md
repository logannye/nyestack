---
name: verify-numerics
description: Check whether machine arithmetic preserves a mathematical result or decision across precision changes, overflow, rounding, quantization, parallel reductions or ports between devices.
---

# Verify the arithmetic the caller actually receives

Identify the mathematical quantity, unit, admissible input range and the decision that consumes it. Freeze the tolerance and equality convention from caller requirements. A small absolute error can reverse a comparison. A low mean error can hide a single unacceptable result.

For an enclosure over a continuous input region or a numerical approximation with a remainder, use `certify-numerical-computation`. Verify separately how the actual implementation rounds and consumes that enclosure.

## Follow the representation

1. Trace each conversion from parsing through storage, computation and output. Pin widths, signedness, intermediate ranges, rounding, overflow semantics and compiler or device modes. Check accumulation and multiplication *before* a widening cast. Define valid responses to nonfinite inputs, underflow and exceptional results.
2. Build an independent oracle using exact integers, rationals or justified higher precision. Check the oracle's own error near the cutoff. Distinguish sensitivity to input perturbations from error introduced by the implementation. Choose an absolute measure near zero and a relative measure where scale warrants it. A bitwise reproducibility requirement also constrains reduction order and target behavior.
3. Propagate uncertainty through the actual operations. Two terms with absolute errors bounded by a and b contribute at most a + b to their sum. Scaling by c scales the bound by |c|. Account separately for new rounding and nonlinear amplification. For a decision x ≥ t an enclosure [lo, hi] establishes acceptance if lo ≥ t and rejection if hi < t. Otherwise refine the computation or return the documented uncertain outcome.
4. Exercise both sides and equality, extrema and cancellation through the shipped path. Change batch splits and reduction order where allowed. Check the caller's branch separately from the returned value. Use `compose-guarantees` for interacting approximations, `check-refinement` for a port and `verify-contracts` for a general bound that covers the runtime semantics.

Report the worst observed error with its input and unit, any changed decisions, the checked build and targets, and whether bounds are derived, machine-checked or sampled. Preserve a counterexample and a nearby valid case.

## Rehearse a threshold crossing

Install this skill, `engineering-mode` and `compose-guarantees` side by side from the same release.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" verify-numerics
```

The [checker](scripts/check.py) compares a trusted `reference` vector of 1–4096 exact values with observed `values` and boolean `decisions` in that order. The policy also pins `unit`, inclusive `threshold` and absolute `max_error`. Facts repeat the unit. Encode exact values as integers or strings such as `"-3/10"`. Preserve the actual represented value, including every significant bit. The example rounds 499/1000 to 1/2 within tolerance but reverses the decision. Supply the final value after any fallback. This checks finite rational cases only. Nonfinite behavior, signed zero and the provenance of the oracle require separate controls.
