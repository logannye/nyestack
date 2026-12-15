---
name: audit-proof-barriers
description: Decide whether a complexity proof falls under a relativization, algebrization or natural proofs barrier. Identify the first unsupported transfer and the assumptions of the limitation theorem.
---

# Test the reach of a proof barrier

Start with the target and one proposed argument. Write down the **method class** the limitation theorem excludes. Label each premise as verified, conditional, violated or unknown. A proof that a method fails has to cover every permitted choice in that method. A single failed construction supplies a narrower conclusion.

## Change the oracle

1. Fix the machines, advice, allowed queries, cost of writing a query and the order in which the oracle and algorithm are chosen. Translate each lemma and try to prove it with the same oracle on both sides. Check whether a step inspects a representation of the oracle that the machines cannot access.
2. For P versus NP, [Baker, Gill and Solovay, §§2–3](https://doi.org/10.1137/0204037) construct oracles giving equality and inequality. A proof of separation valid relative to **every** shared oracle would contradict their equality example. A proof of equality with the same scope would contradict their inequality example. Report which contradiction applies and which lemma first loses its justification. An unproved transfer alone leaves its truth open.
3. For algebraic access, use [Aaronson and Wigderson, Definition 2.3](https://www.scottaaronson.com/papers/alg.pdf#page=9). With Boolean oracle A and admissible extension E, test Cᴬ ⊆ Dᴱ for an inclusion and Cᴱ ⊈ Dᴬ for a separation, for every allowed pair. Check the field, degree and agreement on the Boolean cube. A failure with ordinary oracles does not settle this test.

## Extract the truth-table property

For [Razborov and Rudich, Theorem 4.1](https://mit6875.github.io/PAPERS/natural_proofs.pdf), identify the property used to exclude P/poly. Show that no P/poly family satisfies it at infinitely many lengths. Exhibit a subproperty meeting both tests below on the same lengths.

- **Constructivity.** Give circuits polynomial in the truth table length 2ⁿ for membership.
- **Largeness.** Establish density at least 2^(−O(n)) among all Boolean functions on n bits for sufficiently large n.

State the hardness premise separately. For example, a length-doubling P/poly pseudorandom generator with hardness at least 2^(c k) for a fixed c > 0 at all large seed lengths k suffices, using the paper's circuit size and distinguishing advantage convention. Keep the exclusion conditional. Generic one-wayness alone supplies no such quantitative premise. A missing premise or a proof outside one barrier leaves the proposed lower bound to be checked.

## Test the quantifiers on a two-bit oracle

Run `python3 -IB scripts/example.py` from this skill directory. The [example](scripts/example.py) asks for the OR of two oracle bits after one deterministic query. With the promise that the bits agree, querying the first bit and copying its value works. Delete the promise and compare 00 with 01. The copied answer now fails. For **every** one-query strategy, changing just the unqueried bit of 00 changes the target without changing the observation. The script lists failing inputs for all eight strategies. Picking a different strategy after seeing each oracle would pass.

Return the limitation theorem, instantiated hypotheses, first failed step or contradiction, and the exact surviving claim. This finite exercise tests only oracle access and quantifier order. Use the [computer science guide](../engineering-mode/references/computer-science.md) for actual separations and [statement review](../verify-theorem-correspondence/SKILL.md) before formal replay.
