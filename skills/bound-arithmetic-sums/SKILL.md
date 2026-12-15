---
name: bound-arithmetic-sums
description: Establish cancellation or a main term with error in character sums, exponential sums, divisor sums and arithmetic progressions. Track uniformity in the modulus, interval length and all exceptional terms.
---

# Determine whether cancellation is strong enough

Freeze the summation region, endpoint conventions, multiplicities, weights, phases or characters, normalization and target inequality. Name the varying parameters. Distinguish bounds for one progression, for almost all moduli, for a maximum and for a sum of errors. Set the allowable error from the claim that will consume the result.

## Follow the error through the argument

1. Separate the proposed main term, diagonal, zero frequency, exceptional characters and short boundary intervals as appropriate. For each exact transformation write the transformed range and factor. Test a constant summand and a resonant phase. Both can invalidate a claim of cancellation.
2. Select a method using the actual structure. Periodic terms admit full blocks plus a remainder. A divisor sum may admit a split into complementary regions with the overlap subtracted once. For a weight w and prefix A(k) = Σ₁≤ⱼ≤ₖ a(j), partial summation gives A(N)w(N) + Σ₁≤ₖ<N A(k)(w(k) − w(k+1)). This requires control of prefixes and the weight variation. A bound on the last prefix alone is insufficient.
3. Record each estimate with its constant dependencies, length, modulus, exceptional set and validity range. Check moving parameters at the threshold. Sum error bounds over blocks or prove the cancellation used to combine them. An average absolute error allows exceptional inputs. A small signed total can conceal large individual errors.
4. Compare the final bound with both the trivial estimate and the needed scale. For a positive lower bound require a strict margin after all losses. For a relative asymptotic control zero main terms separately. Return the main term, full error, quantified range and first missing estimate.

On one agent start with the least favorable range. For parallel work label blocks by half-open intervals and parameter values. Reconcile overlaps and gaps, then combine the signed terms before applying any justified global bound. Recheck [uniformity](../prove-uniform-bounds/SKILL.md) when the range changes. Hand any sieve weights to [audit-sieve-arguments](../audit-sieve-arguments/SKILL.md). See the [mathematics guide](../engineering-mode/references/mathematics.md).

## A fixed modulus hides a quadratic error

Sum twice the least nonnegative residue of n modulo q for 0 ≤ n < N, with q ≥ 2. The mean per complete block is q − 1. Write N = bq + r, 0 ≤ r < q. The b full blocks contribute bq(q − 1) and the remaining r terms contribute r(r − 1). Subtracting N(q − 1) gives exactly −r(q − r). Its absolute value is at most ⌊q²/4⌋, attained at a middle residue.

Run the [example](scripts/example.py) from this directory.

```sh
python3 -IB scripts/example.py
```

At q = 4 the error never exceeds four in magnitude. Setting q = 2N gives error −N². The output pairs both regimes at each length, including complete and partial blocks. A uniform constant independent of q fails on this second family.
