---
name: prove-arithmetic-reductions
description: Reduce an integer claim by congruences, prime valuations, factorization or infinite descent. Prove that the surviving classes cover every legal input and lift witnesses back to the original equation. Check effective bounds, computable exceptions and algebraic input costs.
---

# Reduce an integer problem without dropping solutions

First write the original statement with its quantifiers. Put positivity, nonzero denominators, coprimality, distinctness and admissible parameter ranges beside the equation. Specify whether a witness, an exclusion, a count or a classification is required. A necessary congruence can suffice for exclusion. A construction needs a return map.

## Prove the reduction

1. Choose a modulus or prime from the obstruction you need. For valuations, distinguish zero from finite valuation and handle equal valuations of summands separately. A sum can acquire extra factors by cancellation. Before dividing a congruence by a nonunit, check divisibility and adjust the modulus. Include primes dividing coefficients or denominators.
2. Describe each branch by a predicate on the **original** variables. Prove that every legal assignment lands in some branch. For a count, account for overlaps, multiplicities of lifts and units or signs identified by normalization. When combining congruences with different moduli, check agreement modulo their gcd.
3. Prove the exact implication used in each branch. For descent, state an integer measure bounded below, verify a strict decrease and preserve every hypothesis needed to repeat the step. For a parametric family substitute the lifted tuple back into the equation and verify all side conditions. Check the first input, a singular residue and a boundary where a denominator vanishes.
4. Close the finite-to-infinite step. Explain why the predicate is periodic with the chosen period or why a bound covers every possible exception. Use [finite coverage](../verify-exhaustive-search/SKILL.md) for an enumeration and [symbolic computation](../perform-symbolic-computation/SKILL.md) for an identity. If local tests are being used to assert global existence, check [local and global obstructions](../analyze-local-global-obstructions/SKILL.md).

Return the reduction, coverage argument, directions proved, witnesses or exclusions and first unresolved branch. For parallel work pin the original domain and modulus with each branch ID. Have one reader check the union and reconstruct a lift independently. A change to the normalization reopens dependent counts. See the [mathematics guide](../engineering-mode/references/mathematics.md).

When the reduction is meant to yield an algorithm, use the [effective arithmetic checklist](references/effective-arithmetic.md) to distinguish a finite exception set, a computable cutoff and the bit cost of using it.

## A lost pair of residues

Solve 6x ≡ 9 modulo 15. In general let g = gcd(a,m) for ax ≡ b modulo m with m positive. There is no solution unless g divides b. Otherwise, m divides ax − b exactly when m/g divides (a/g)x − b/g. The reduced coefficient is a unit modulo m/g when m/g > 1. Modulus one imposes no restriction. The single reduced class lifts to g classes modulo m.

Run the [example](scripts/example.py) from this directory.

```sh
python3 -IB scripts/example.py
```

The reduced class 4 modulo 5 gives 4, 9 and 14 modulo 15. Dividing both sides by three while retaining modulus 15 selects only 9. Changing the right side to 8 obstructs every class.

## A uniform positive even case

With Lean 4.37.1 run `lean -DwarningAsError=true references/Even.lean` here. [Even.lean](references/Even.lean) proves the Erdős–Straus identity for every n = 2k ≥ 2 using k, 2k and 2k as denominators. Check positivity before canceling. Repetition is allowed. The proof uses propext, Classical.choice and Quot.sound. Replacing the last denominator by 3k fails already at k = 1. Odd n require another argument.
