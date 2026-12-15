---
name: develop-mathematical-theory
description: Refine a proposed mathematical statement, construct a counterexample or develop a general proof in theoretical or computational research. Use verify-contracts for guarantees about shipped code. For rewriting, distinguish weak and strong normalization.
---

# Discover the statement that survives

Write the proposed result with its domain, quantifiers in order, assumptions and conclusion. Expose which objects may depend on which others. A separate estimator for each distribution can be much easier to exhibit than one estimator that works across the whole family. For a probabilistic result, name every random choice and what is held fixed.

If the statement is still hidden in examples, use `discover-conjectures` to separate rival patterns. For a bound, identify the constrained resource. Use `develop-learning-theory` for labeled samples, `apply-information-theory` for information and `prove-complexity-bounds` for computation. Use `validate-probabilistic-inference` to check a posterior used in the argument.

When one constant must survive a changing cutoff, use [uniform estimates](../prove-uniform-bounds/SKILL.md). For a quantum Hamiltonian use [spectral analysis](../analyze-quantum-spectra/SKILL.md) to distinguish an eigenvalue from its weight in a specified vector. A family of such weights can require both checks.

For a mechanized theorem, give `formalize-mathematics` the original statement before sharing a proposed proof. Check the definitions, quantifier order and any extra assumptions independently.

## Work from both ends

Test the smallest legal cases, degenerate inputs, equality and limiting regimes. Look for a pair of indistinguishable inputs requiring different outputs, a symmetry the claim breaks or a parameter that makes the claimed bound vacuous. Verify that a proposed witness satisfies every premise. Recheck numerical leads by exact calculation or a justified enclosure.

Try a construction alongside the obstruction. For a rate, compare upper and lower bounds under the same access model, units, constants and parameter range. For an implication, try the converse. Track where each assumption enters. Remove one and seek a counterexample or a stronger theorem. When repairing a false statement, keep the original witness and explain why the revised premises still cover the motivating examples.

State the decisive lemma. Derive it, cite its exact source and check its hypotheses, or mark it open. Check the direction of each implication and trace dependencies to avoid circular reasoning. Stop at a disproof, a complete argument or the smallest unresolved step within budget. Distinguish computational evidence, a mathematical proof and a machine-checked theorem. Use `map-prior-art` to investigate priority and `verify-contracts` for formalization and implementation correspondence.

For a formalization, map each quantifier and premise to the exact checked declaration. List any bridge still needed from the application, including representation, attainability and degenerate cases. Replay in a clean pinned environment, inspect transitive axioms and try one false strengthening that must fail for the mathematical reason expected. Keep a theorem conditional when the bridge is open. An executable solver needs separate correspondence evidence.

For rewriting and type systems, use the [normalization reference](references/normalization.md) to check the reduction positions, substitution and the scope of a termination claim.

## A constant field and a conserved quantity

Suppose two cells have volumes 1 and 2. An update swaps their densities. Every constant field stays fixed. Yet densities (1, 0) become (0, 1), so total mass rises from 1 to 2. This refutes the conjecture that preserving constants guarantees conservation.

For real column densities x, fixed linear update A and volume vector v, the update conserves mass for every x if and only if vᵀA = vᵀ. Sufficiency follows by multiplying by x. Necessity follows by testing each coordinate vector, which isolates one column. Preserving constants instead requires A to map the all-ones vector to itself.

An update sending (a, b) to (b, (a + b)/2) satisfies both conditions for these volumes. If the update becomes nonlinear, the basis tests alone no longer suffice.

For an open problem, check the current formulation and the next unresolved implication in the [mathematics guide](../engineering-mode/references/mathematics.md).
