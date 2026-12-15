---
name: verify-algebraic-algorithms
description: Determine which algorithm and exponent follow from a bilinear identity, tensor decomposition, degeneration or transform. Check recursive composition, interpolation and coefficient costs.
---

# Derive the algorithm behind an algebraic identity

Fix the input shape, field or ring, required outputs and cost model. Distinguish a count of scalar products, a bound on all arithmetic and a bound on bit operations. Identify the family parameter before treating a small instance as a base case.

1. **Verify the identity.** Write the linear forms, their products and the output recombination. Expand every basis pair for a bilinear map. Check all output coordinates, variable order, characteristic and allowed denominators. For matrix blocks verify that the multiplication order survives substitution. Use [symbolic computation](../perform-symbolic-computation/SKILL.md) to check the fixed identity.
2. **Classify the witness.** An exact decomposition with r products bounds rank from above. For a degeneration expand in the parameter, factor out the common power and show the leading coefficient is the target. Identify poles and all forbidden specializations. This can bound border rank. To extract an exact coefficient from evaluations, prove a degree bound, supply enough distinct legal points and charge every evaluation and interpolation. Include field extension and conversion costs.
3. **Build the family.** Prove how subproblems fit the same input type and how to recover every requested coefficient. Write the recurrence including linear maps, cross terms and padding. Solve it at supported sizes and bound the loss at intermediate sizes. A direct tensor power may compute a different product than the one requested. Supply the embedding and projection.
4. **Price the representation.** Bound coefficient heights, denominators and temporary storage through the recursion. Identify any preprocessing that depends on the instance or size. Use [model simulations](../verify-model-simulations/SKILL.md) when translating to a bit machine. Carry nonuniform advice, unknown rounding or an unresolved conversion explicitly.

Return the identity, exact or limiting interpretation, family construction and strongest supported cost with its assumptions. Pin one coefficient domain and ordering for workers handling separate steps. See the [computer science guide](../engineering-mode/references/computer-science.md).

## Three products and a singular limit

Over the rationals multiply polynomials by splitting at half length m. Write the inputs as A + xᵐB and C + xᵐD. Compute AC, BD and (A+B)(C+D). Subtract the first two from the third to obtain AD+BC. Add the three coefficient arrays at offsets 0, m and 2m, including overlaps. Pad both inputs to the next power of two. For length n this gives T(n) = 3T(n/2) + O(n), hence O(n^(log₂ 3)) arithmetic operations. For integer inputs with b-bit magnitudes the recursive input sums have at most b + log₂ n bits. Even allowing a constant factor of growth at each recombination gives O(b + log n) bits per intermediate coefficient.

A different target keeps only ac and ad+bc for two linear inputs. For t ≠ 0 compute ac and (a+tb)(c+td). Subtract ac from the latter and divide by t. The second output is ad+bc+tbd. Its constant term gives the target, so the construction bounds border rank by two. Direct substitution into the division at zero is undefined. Averaging the outputs for t = 1 and −1 recovers the exact answer using three products with shared ac.

Run the [example](scripts/example.py) from this directory with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

The length-three inputs pad to four and use nine scalar products. The second check isolates the extra tbd term on the basis pair x, x and recovers the truncated answer by interpolation.
