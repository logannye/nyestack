---
name: analyze-definability
description: Decide whether a relation, set or function is definable in a given language. Track parameters, model class, formula complexity, transfer and obstructions by indistinguishable tuples.
---

# Test what the language can distinguish

Fix the logic, signature, sorts, equality, allowed parameters, formula fragment and arity. Name the structure, class of structures or theory. Write whether one formula must work uniformly, whether parameters can vary, and how the intended relation is specified outside the language.

1. **Build a candidate.** Give the formula and interpret every symbol. Expand abbreviations and check the complexity restriction after expansion. For a function verify existence and uniqueness on the required domain. Prove both inclusion directions in arbitrary allowed models or limit the conclusion to the stated structure.
2. **Try to separate two tuples.** In first-order logic an automorphism fixing all parameters preserves truth. Check atomic formulas first, then Boolean operations and quantification using bijectivity. Exhibit such an automorphism carrying a positive tuple to a negative one to rule out a definition. Failure to find one leaves the question open. Invariance alone need not yield a formula.
3. **Check the transfer required.** For uniform claims consider two structures or an elementary extension with the relevant parameters. Show the candidate truth must agree by an applicable preservation theorem or an explicit argument. Distinguish agreement on bounded quantifier rank from agreement on every formula. To exclude all finite ranks using different pairs, give the construction at each rank.
4. **Perturb the signature.** Name a previously invisible element, remove a function, or add an ordering. Retain the original failure separately. An enumeration order used by a program can introduce a parameter unavailable to the formula.

Return the formula and proof, a separating pair with its preservation argument, or the precise unresolved rank or model class. For parallel searches keep the same signature and parameter list on every result. Use [justify-symmetry-reductions](../justify-symmetry-reductions/SKILL.md) for orbit coverage and [prove-decidability-reductions](../prove-decidability-reductions/SKILL.md) if an effective algorithm is also claimed. See the [mathematics guide](../engineering-mode/references/mathematics.md).

## Selecting one endpoint

Run [the example](scripts/example.py) here with `python3 -IB scripts/example.py`. In the three-vertex path with only adjacency and equality, having exactly one neighbor defines the pair of endpoints. Reversal preserves adjacency and moves vertex 0 to vertex 2, ruling out a parameter-free definition of the singleton {0}. If a constant names vertex 2, the formula “has exactly one neighbor and differs from the constant” selects {0}. The numerals in the program index the structure externally.
