---
name: audit-sieve-arguments
description: Audit a prime or almost-prime sieve. Check local admissibility, signed weights, distribution range and whether the surviving integers imply the claimed result.
---

# Identify exactly what survives a sieve

Write the unsifted sequence including multiplicity, excluded residue classes at each prime, cutoff convention, parameter range and intended count. Test a prime that divides a coefficient or every value of a polynomial. A fixed divisor may force a special case when the value equals that divisor.

## Recover the implication

1. **Define the target indicator.** Distinguish primality, bounded number of prime factors, absence of small prime factors and simultaneous primality of several forms. Check signs, units, repeated factors and prime values removed by the sieve itself. For each prime count the distinct excluded residues, including coincidences. Justify any multiplicative extension by the modulus structure.
2. **Prove the direction of the weights.** For an upper bound show that the weight dominates the indicator pointwise or prove the precise aggregate inequality. Reverse the comparison for a lower bound. Test a survivor, a number with one excluded factor and one with several. For a truncated inclusion-exclusion sum, check the parity of the last retained order.
3. **Sum the main terms and remainders.** Expand products and squares before checking the level of distribution. The least common multiple of two supported divisors can exceed that level. Bound every weighted remainder with the required uniformity. Use [arithmetic sums](../bound-arithmetic-sums/SKILL.md) for cancellation. Require a positive lower bound after the errors for a claimed existence proof.
4. **Account for contamination.** Bound surviving composites and discarded exceptions in the needed direction. Ask whether the same information could allow all survivors to have two prime factors. Locate the extra input that distinguishes primes. For infinitude show how new witnesses escape every fixed initial segment.

Return the indicator comparison, weights and support, local factors, main term, remainder, residual unwanted mass and exact conclusion. If workers split by divisor range, freeze the expanded coefficients first. Recombine the signed sums and check coverage against the original support. See the [mathematics guide](../engineering-mode/references/mathematics.md).

## A perfect survivor count can still overcount primes

On integers from 11 to B inclusive, remove multiples of 2, 3, 5 and 7. With k distinct excluded factors the inclusion-exclusion weight through order j equals Σ₀≤ᵢ≤ⱼ (−1)ⁱ binom(k,i). For k positive the sum is (−1)ʲ binom(k−1,j) by Pascal's rule, taking out-of-range terms as zero. A survivor has weight one. Thus even truncations give upper bounds and odd truncations give lower bounds for the survivor count.

Run the [example](scripts/example.py) from this directory.

```sh
python3 -IB scripts/example.py
```

Every surviving composite has least prime factor at least 11, so the first possible one is 121. At B = 120 the complete count agrees with the prime count. At B = 121 the sieve counts one extra integer. Even an exact inclusion-exclusion calculation needs the final comparison.
