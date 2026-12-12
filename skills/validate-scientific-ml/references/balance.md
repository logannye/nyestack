# Check a small mass balance with uncertain reference densities

Run from the installed skill directory with Python 3.10 or newer.

```sh
python3 -IB scripts/balance.py < examples/balance.json
```

Use [this input](../examples/balance.json) as a template. The [checker](../scripts/balance.py) reads one UTF-8 JSON object on standard input. Provide finite decimal numbers without exponents, at most 48 characters per number, and up to 64 KiB overall. Duplicate keys, unsupported fields and infeasible totals fail with exit 2. Valid results exit 0. Inspect the Boolean `certified` and exact fraction strings in the report.

## Contract

The observations correspond to the same physical cells and time at two mesh spacings. Check the mapping and units first. Use a positive integer refinement ratio r = coarse spacing / fine spacing from 2 through 8, and an independently justified leading error order p from 1 through 6. A two-point fit cannot establish the order or validate the uncertainty radii.

- Set `refinement`, `order`, a positive target `total` and nonnegative `tolerance` in mass units.
- For 1–12 aligned cells give equal-length arrays of positive `volumes`, `coarse` and `fine` densities, nonnegative absolute density `radii` and nonnegative raw `predicted` densities of positive integrated mass.
- Optionally submit central **masses** as `reported_centers` to catch transcription or rounding errors. For nonterminating decimals, omit this field and preserve the returned fractions.

Write b = rᵖ. Extrapolation gives central mass Vᵢ(b fᵢ − cᵢ)/(b−1) from fine density fᵢ and coarse density cᵢ. Subtract and add Vᵢ times the density radius and intersect with nonnegative masses. The uncertainty set consists of all points in this box with the specified total. Convert raw predictions to cell masses and scale all by one factor to the same total. The supplied studies must actually use this deployment rule. Other constraints or transformations need a new analysis.

## Why the result is tight

For two vectors with the same total, half the sum of absolute discrepancies equals the sum of positive excesses. This is the maximum predicted excess over any subset S. If L and U denote bounds and T the total, the smallest feasible reference mass on S is the greater of L(S) and T − U(outside S). Start at all lower bounds and distribute the remaining mass to the outside first. This attains the minimum. Enumerating all subsets therefore gives the exact worst discrepancy, and that fill order supplies a feasible witness. Exponential enumeration limits this tool to small cases.

In the example the deployed masses are (3,6,1). The worst discrepancy is 2, attained at (1,13/2,5/2). Equality qualifies under the inclusive tolerance. A rounding error in just one center can change the feasible set even when the final verdict stays the same. Recompute the reported witness from the original observations. Keep certification conditional on the given uncertainty set and units.
