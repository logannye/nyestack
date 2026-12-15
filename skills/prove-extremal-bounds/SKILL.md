---
name: prove-extremal-bounds
description: Determine an extremal value or growth rate by matching feasible constructions with universal obstructions. Check gaps, integrality, exceptional sizes and equality cases across a family.
---

# Bracket an extremal quantity

Fix the admissible objects at each size, the optimization direction, normalization and conventions for empty classes or unattained extrema. Specify whether the question asks for an exact value, a rate, a leading constant or the classification of optimizers. A matching order of growth still leaves the constant open.

## Work from both sides

1. **Construct.** Give an admissible family and compute its objective on the original objects. Track parity, divisibility and exceptional sizes. Justify any interpolation to missing sizes. For a maximum this supplies the lower bound. Reverse the directions for a minimum.
2. **Obstruct.** Take an arbitrary admissible competitor. Derive a bound by charging, double counting, compression, a dual witness or a forbidden configuration. Prove every operation preserves admissibility and has the required monotonicity. For a relaxation, exhibit the embedding and compare objectives. Use [certify-optimization](../certify-optimization/SKILL.md) for a fixed instance with a checkable optimization certificate.
3. **Close or measure the gap.** Align parameter ranges and constant dependence. Round only after proving discreteness. Record exact bounds even if a gap remains. For an asymptotic result, check that the errors vanish on every required sequence of sizes. Test small cases and an exceptional congruence class.
4. **Inspect equality.** Trace which inequalities must be tight, including slack allowed by rounding. Check the resulting structure actually realizes the objective. Classifying all extremizers or near-extremizers needs separate implications.

Carry the construction, universal inequality, gap by regime and unsettled equality claims into the [proof plan](../plan-proof-reductions/SKILL.md). When different workers supply the two sides, compare on one identical size and object class before combining. See the [mathematics guide](../engineering-mode/references/mathematics.md).

## Independent vertices of a cycle

In a simple cycle of length n ≥ 3, sum the adjacent selection inequalities xᵢ + xᵢ₊₁ ≤ 1. Every vertex occurs twice. An integral selection has size at most ⌊n/2⌋. Selecting the first ⌊n/2⌋ even indices starting at zero attains that bound, including across the closing edge.

Run [the example](scripts/example.py) from here with `python3 -IB scripts/example.py`. It checks cycles of sizes three through eight. On five vertices the fractional assignment of one half everywhere attains 5/2, while the largest legal set has size two. Selecting every even index would include adjacent vertices 0 and 4. On six vertices the same shortcut succeeds.
