---
name: construct-derandomizations
description: Replace randomness with a hitting set, sampler, pseudorandom generator or conditional expectations. Prove coverage or error for the stated class and bound deterministic construction and enumeration.
---

# Remove the random choices from an algorithm

Start with the randomized test, its success event on each fixed input and the deterministic answer required. Fix the class of distinguishers or polynomials, access model, field, degree, error budget and available advice. For an adaptive test include the full computation on the random tape in the class being fooled.

1. **Choose the obligation.** For one-sided witness search show that every promised positive case has a successful seed and no negative case passes. For two-sided decisions bound the change in acceptance probability on every legal input. The resulting intervals must still fall on opposite sides of the decision threshold. Hitting one accepting seed alone gives no estimate of that probability.
2. **Construct the replacement.** Give the generator for each length, including required parameters, or describe how to fix each coin while preserving a conditional expectation. Prove the needed estimates are computable at the stated precision. For a probabilistic existence argument use [probability bounds](../prove-probabilistic-bounds/SKILL.md). A separate list of good seeds for each length can serve as advice only under an explicit nonuniform model with enough bits.
3. **Run it deterministically.** Enumerate all 2ˢ seeds of an s-bit generator and charge construction, evaluation, aggregation and counter space. Count multiplicity for a probability estimate. For a direct hitting set count actual points. Prove that evaluation, including any field extension, is legal under the original access assumptions. Check [complexity bounds](../prove-complexity-bounds/SKILL.md) on the combined work.
4. **Challenge the guarantee.** Remove one point, permit one more degree or substitute a test outside the fooled class. Seek a missed witness or a bias that crosses the threshold. Preserve the strongest surviving result and any conditional hardness assumption.

Return the explicit construction or existence claim, coverage lemma, decision rule and resources. Have a second reader verify the generator's actual output against the family used in the proof. See the [computer science guide](../engineering-mode/references/computer-science.md).

## Identity testing over five elements

A nonzero univariate polynomial of degree at most d has at most d roots over a field. Each distinct root removes a linear factor and reduces the degree. For d < 5 enumerate the residues 0 through d in the field of five elements. This gives a uniform hitting set with d + 1 evaluations. For dense coefficients Horner's rule takes d multiplications per point using one accumulator and a counter in addition to input storage.

Run the [example](scripts/example.py) here with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

The three points 0, 1, 2 hit all 124 nonzero coefficient triples. The first two miss x(x−1). Even all five points miss the nonzero formal polynomial x⁵−x. An evaluation oracle restricted to this field cannot distinguish that polynomial from zero. The finite exercise says nothing about efficient hitting sets for arbitrary circuits.
