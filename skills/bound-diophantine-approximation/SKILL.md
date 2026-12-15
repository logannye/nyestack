---
name: bound-diophantine-approximation
description: Prove or challenge rational approximation bounds, irrationality measures and small linear forms. Track heights, exact nonvanishing, independence and denominator growth.
---

# Turn a small error into an arithmetic statement

State the target numbers, permitted coefficients and relations, degree bounds, absolute values, height convention and strictness of the target inequality. For p/q take q positive. Specify whether the denominator is reduced. Separate one excellent approximation, infinitely many distinct ones and an eventual bound for all admissible approximants.

1. **Find a discrete obstruction.** Transform the small quantity into an integer, a determinant or a norm with a known denominator. Show explicitly why it cannot vanish. A repeated approximant, a vanishing linear form or a rational dependence can destroy the argument. Check the singular case before dividing by conjugate factors.
2. **Cost each transformation.** Bound every conjugate, coefficient, common denominator and normalization in the same height. For a linear form qα − p, returning to α − p/q costs a factor of 1/q. State which constants are effective and on which inputs they depend. For intervals use [certified enclosures](../certify-numerical-computation/SKILL.md), including endpoint cases.
3. **Match the quantifiers.** For a constructed sequence prove distinctness and unbounded reduced height. A subsequence gives examples of approximation. Extending a lower bound to all heights needs coverage of gaps or a separate argument. For a proposed contradiction put the upper and lower bounds side by side and exhibit where strict separation starts.
4. **Challenge the strongest inference.** Replace the target with a rational or a dependent tuple and locate the precise step that breaks. For transcendence, excluding rational values alone leaves algebraic irrational values open. Report any dependence or degree hypothesis still assumed.

Return the height range, nonvanishing witness, two inequalities with constants, exceptions and resulting exponent or open gap. If separate workers prove upper and lower bounds, compare the reduced heights and the exact expression on both sides before joining them. See the [mathematics guide](../engineering-mode/references/mathematics.md).

For an algorithm that needs to tell two values apart, use [effective arithmetic](../prove-arithmetic-reductions/references/effective-arithmetic.md) to turn a separation estimate into a stopping rule and a bit bound.

## Quadratic separation and matching approximants

For 0 ≤ p/q ≤ 2 the absolute difference from √2 is

`|p² − 2q²| / (q² (p/q + √2))`.

The numerator is a positive integer. In a hypothetical equality the two sides p² and 2q² would have even and odd 2-adic valuations respectively. The denominator is strictly below 4q². Thus the difference exceeds 1/(4q²). Fractions outside this interval are more than 1/4 away.

Beginning at (1,1), send (p,q) to (p+2q,p+q). This flips the sign of p² − 2q², preserves 1 ≤ p/q ≤ 2 and strictly increases q. A common divisor must divide a norm of magnitude one. These reduced approximants therefore have error below 1/(2q²) because the sum p/q + √2 exceeds two.

Run the [example](scripts/example.py) here.

```sh
python3 -IB scripts/example.py
```

The eight pairs have alternating norm −1 and 1. Substituting √4 with p/q = 2/1 makes the norm zero, exposing the essential nonvanishing step. The infinite sequence follows from the recurrence argument.
