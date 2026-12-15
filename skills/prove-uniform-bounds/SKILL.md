---
name: prove-uniform-bounds
description: Prove or challenge estimates with constants independent of a changing cutoff, volume, graph, sample size or other regulator. Locate a lost factor in a limit or a normalization with a shrinking denominator.
---

# Locate the first estimate too weak for the limit

Start with what must stay bounded, on which family and in which order of limits. For a fixed identity use [develop-mathematical-theory](../develop-mathematical-theory/SKILL.md). For a forecast from measurements use [test-scaling-laws](../test-scaling-laws/SKILL.md). For spectral support, sector selection or overlap with an eigenstate use [analyze-quantum-spectra](../analyze-quantum-spectra/SKILL.md).

1. **Fix the quantifiers.** State what varies and what is held physical. Specify who chooses the family, constants and threshold, and which parameters each may depend on. Separate an exhibited family, a selected subsequence and existence of a matched trajectory.
2. **Work backward.** Clear positive denominators and write the required numerator rate. Charge every approximation in those units. Then work forward from each proved upper or lower estimate. Track the norm, state, domain, sector, multiplicity, exceptional sets, logarithms and uniformity range. Flag any unknown dependence.
3. **Find the loss.** Compare the two calculations at each inequality. Test a saturating example and a case with cancellation. Check whether rescaling changes an intermediate hypothesis. Compare a global norm with the action on the actual state. Keep assumptions fixed across routes.
4. **Return a decision.** Give the family, target, best justified estimate, first gap and a concrete repair or admissible counterexample. If a stronger sufficient route fails, try the weaker quantity the conclusion actually consumes. State what a reformulation still leaves to prove.

If simple power counting stalls, [choose a repair](references/rates.md) for moving peaks, exceptional sets, borderline sums, competing errors or a change of norm.

For a parameterized or fine-grained complexity claim, track which constants and exponents survive the [chain of reductions](../prove-complexity-bounds/references/reduction-chains.md).

## Check a derivation

From this skill directory, run the [worked example](examples/example.json) with Python 3.10 or newer.

```sh
python3 -IB scripts/bounds.py examples/example.json
```

The [calculator](scripts/bounds.py) reports a four-power gap. An upper estimate permits growth here. To prove growth one needs separate evidence. See the [proof rules, repairs and input format](references/rates.md) for the calculation and its limits.
