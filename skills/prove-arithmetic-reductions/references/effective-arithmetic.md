# Can the arithmetic proof be executed?

Name the input encoding, height convention, allowed constants and requested output. Record separately an existence argument, a terminating construction and a bit bound. A missing estimate for the running time leaves a valid termination argument intact.

1. **Expose exceptions.** For each input, distinguish finitely many exceptional indices, a computable list or cutoff covering them, and efficient access to that list. A theorem that exceptions are finite gives no general signal to stop enumeration. Given a cutoff, supply the test at every index and the argument beyond it. An upper index of 2ⁿ has short notation but scanning the range costs exponentially many steps in n.
2. **Represent the elements.** For a real algebraic number use an integer polynomial and a rational interval isolating the chosen root. Verify isolation and multiplicity. Specify a compatible embedding when combining fields. Bound the degrees, heights, denominator sizes and intermediate coefficient growth. Check equality exactly before relying on separation of unequal values.
3. **Make precision effective.** Derive an explicit nonzero lower bound with computable constants. Choose enough bits that the complete propagated error is strictly smaller. Verify the threshold and charge refinement plus exact comparisons. See [Diophantine approximation](../../bound-diophantine-approximation/SKILL.md) and [numerical enclosures](../../certify-numerical-computation/SKILL.md).
4. **Price the search.** For lattices include basis encoding, dimension, norm and exact versus approximate objective. A short candidate still needs an exclusion of shorter vectors. For finite fields record the characteristic, extension degree, defining irreducible polynomial, representation of group elements and cost of any assumed order or factorization information. Charge field construction, inversions and conversions alongside the number of operations. Use [model simulations](../../verify-model-simulations/SKILL.md) for a change of machine.

## An effective stopping rule

For nonnegative integer M, the positive integers j satisfying j² ≤ M have the exact cutoff ⌊√M⌋. Its binary representation can be found by binary search in [0,M+1) with O(log(M+2)) comparisons of squares. Listing the exceptions explicitly can require exponentially many writes in the input length.

For D ≥ 1 compare the positive square root of D with p/q for p ≥ 0, q > 0. Handle p² = Dq² first. Otherwise rationalization gives distance at least 1/(q²(D+1)+pq) because the absolute integer numerator is at least one and √D ≤ D+1. If the denominator in this estimate has b bits, a dyadic interval of width 2⁻ᵇ around the root separates the two numbers. Obtain its lower endpoint by taking the integer square root of D multiplied by 2^(2b) and scaling back. All operand lengths are linear in the total binary input length. Binary search and schoolbook arithmetic therefore suffice in polynomial bit time.

From the skill directory run the [example](../scripts/effective_arithmetic.py).

```sh
python3 -IB scripts/effective_arithmetic.py
```

It gives the cutoff 1,048,576 for M = 2⁴⁰ without allocating the list. The enclosure resolves 99/70 against √2. The equality case 6/3 against √4 requires no refinement. For a general [decision procedure](../../prove-decidability-reductions/SKILL.md) record the first missing effective step on either answer.
