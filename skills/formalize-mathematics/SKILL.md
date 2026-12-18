---
name: formalize-mathematics
description: Translate a mathematical argument into a precise formal statement, coordinate lemma proofs and independently check the final theorem, assumptions or countermodel. Use verify-contracts for correspondence to shipped software.
---

# Formalize the intended theorem

For every proof, edit and verification, apply the [standing Research Atlas procedure](../engineering-mode/references/knowledge.md#connect-formal-work-to-the-private-research-atlas). Search for existing results and obstructions first. Demonstrate compatibility with the library by a joint import and typed application or equivalent verifier check. Record new results, counterexamples and limits with evidence, then refresh and confirm the entry ID. Treat an unavailable library or unsupported transfer as pending.

Start from a statement an independent reader can compare with the checked result. For a conjecture still changing under examples, first use [develop-mathematical-theory](../develop-mathematical-theory/SKILL.md).

For a rewriting theorem, compare the [normalization statements](../develop-mathematical-theory/references/normalization.md) before replay. Check the binders, annotations and permitted contexts in the actual reduction relation.

1. **Freeze the question.** Specify the types, universes, operations, hypotheses, quantifier order and conclusion. State which dependencies are allowed. In a bound, deciding whether the constant may depend on the input can change the problem entirely. Record an admissible instance and a neighboring false statement with a witness.
2. **Check the translation independently.** Translate each symbol back to its mathematical meaning. Review coercions, default values at singularities, empty domains and hidden typeclass assumptions. Reconcile definitions as well as the theorem signature. A proof under contradictory assumptions can be perfectly valid and scientifically useless.
3. **Divide at precise lemma statements.** Give each worker the same pinned imports and definitions, a fixed declaration and a list of available dependencies. Track unresolved leaves. If a premise changes, revisit its consumers before using the new result. Preserve a proof of a weaker theorem as a separate result.
4. **Replay and try to break it.** Use the project's proof assistant for quantified mathematics. Run the [Lean checks](references/method.md#replay-a-lean-theorem) where relevant. For propositional reasoning use the small checker below. Mutate one premise or the conclusion and confirm a concrete obstruction. A failed tactic leaves the statement open.
5. **Return the exact claim.** Include the original statement, checked declaration, trusted assumptions, revisions, replay instructions, control outcome and any remaining bridge. For an executable implementation also use [verify-contracts](../verify-contracts/SKILL.md). Reopen stale dependencies with [maintain-proofs](../maintain-proofs/SKILL.md).

## Check an implication chain

Install this skill alongside `engineering-mode` from the same release. From this skill directory run

```sh
python3 -IB ../engineering-mode/scripts/science.py formalize-mathematics examples/problem.json examples/evidence.json
```

The [problem](examples/problem.json) supplies P → Q and Q → R. The [proof](examples/evidence.json) introduces P locally, obtains Q and then R, and discharges P to prove P → R. Changing the goal to R loses the result. Taking P, Q and R all false satisfies the original premises and falsifies that stronger goal.

Use the [rule table and countermodel format](references/method.md) for your own problems. Preserve the trusted problem independently of the proof author. Propositional atoms stand for complete propositions. Any mathematical content assigned to them needs separate justification.

## Replay a proof in Lean

The [exporter](scripts/export_lean.py) translates a checked proof to a theorem with explicit propositions and premises. Run from this directory with Python 3.10+ and a trusted Lean 4.29.1 executable. Use a fresh output path.

```sh
python3 -IB scripts/export_lean.py examples/problem.json examples/evidence.json > Claim.lean &&
lean -DwarningAsError=true Claim.lean
```

Compare the emitted statement and atom mapping with the original problem independently. The example derives P → R from P → Q and Q → R. Require Lean to report no axioms. Proof-local atoms absent from the statement are uniformly instantiated with False, preserving the theorem’s binders. Identifiers in terms are generated, and neither input can supply Lean code. Export alone gives no kernel verdict. Review the translation and retain the source, input hashes, Lean version and output.

To locate library prerequisites, search for a proof or lift a finite computation, use the [mathematics guide](../engineering-mode/references/mathematics.md).
