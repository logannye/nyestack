---
name: verify-relative-consistency
description: Audit a relative consistency or independence argument. Separate object theory and metatheory, prove the consistency transfer in its stated direction and check preservation requirements for model constructions.
---

# State exactly which consistency implication follows

Write the base theory T, target U, background theory M, languages and proof calculi. Define Con(T) precisely, for example as absence of a coded T-derivation of contradiction. State what M is assumed to prove. Keep syntax, existence of a model and existence of a model with extra properties separate.

## Trace the argument in the required direction

- **Syntactic transfer.** To show Con(T) implies Con(U), transform any U-proof of contradiction into a T-proof of contradiction. Specify how formulas, equality, bound variables, axioms and inference rules translate. Check that the interpreted domain exists and that contradiction translates to something T refutes. For axiom schemes justify the entire family. State how M verifies the proof transformation.
- **Semantic transfer.** Starting with exactly the promised hypothesis, obtain a suitable source model, construct a target model and verify its axioms. Justify any conversion between syntax and semantics in M. If the construction needs a countable transitive model, isolate that premise and prove the bridge or leave the result conditional on it. For forcing check the ground model, genericity, interpretation of names, truth argument and each claimed preservation of cardinals or other structure.
- **Independence.** For a sentence φ over a consistent T, check consistency of both T + φ and T + ¬φ relative to the stated assumptions. Identify which side rules out which derivation. A failed tactic or a single extension leaves the other side open.

Check ambient uses of choice, classical reasoning, reflection or stronger axioms. Distinguish assumptions of the mathematical construction from those used to verify it. Give [audit-proof-dependencies](../audit-proof-dependencies/SKILL.md) the compiled declarations and an explicit map of the theories. If different workers handle the two directions, compare their base theory, sentence encoding and metatheory before joining the results. Return each implication, remaining assumptions and any failed preservation claim via the [mathematics guide](../engineering-mode/references/mathematics.md).

## A propositional transfer with a stronger claim that fails

Run [the example](scripts/example.py) from here with `python3 -IB scripts/example.py`. Let T require p or q and U require exactly one. Sending a T-valuation (p,q) to (p,¬p) gives a U-valuation. Forgetting the extra restriction sends every U-valuation to a T-valuation. Preserving both original truth values in the forward direction fails at (true,true).

This checks semantic satisfiability transfer for two Boolean variables. The two T-valuations (true,false) and (true,true) also separate the exclusive-or sentence from its negation. No inference about infinite theories or a particular formal consistency predicate follows from this truth table.

## Check the selector assumption

With Lean 4.29.1 run `lean -DwarningAsError=true references/Section.lean` here. [Section.lean](references/Section.lean) assumes a designated element in every fiber and derives a right inverse and its injectivity. An arbitrary reverse injection can fail this law, as the Boolean example shows. The declarations use no axioms. The explicit selector is a hypothesis. Neither the existence of selectors for arbitrary surjections nor a relative consistency result follows.
