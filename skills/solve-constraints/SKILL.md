---
name: solve-constraints
description: Encode a feasibility or counterexample question as constraints. Find and check a satisfying witness or replay a refutation for a precise domain. Use verify-exhaustive-search for partition coverage and certify-optimization for objective bounds.
---

# Decide whether a construction exists

Write the original predicate and its quantifiers first. To refute a universal claim, ask for a legal instance satisfying every premise and violating the conclusion. Pin domains, arithmetic, indexing and the meaning of a partial assignment. Preserve a known feasible instance and one whose impossibility follows directly.

## Check both directions of the encoding

1. Give each variable a meaning. For a witness, decode a satisfying assignment and evaluate the original predicate independently. For impossibility, show that **every** legal solution would extend to a satisfying assignment. Extra restrictions, symmetry breaking and an insufficient bit width can invalidate this direction.
2. Choose the solver and evidence together. For Boolean clauses, request an assignment or a proof with replayable steps. For arithmetic or richer theories, check their semantics and any reduction separately. Record assumptions, preprocessing, solver version, limits and undecided cases.
3. Replay against the controller’s original constraints. Challenge the result by dropping a decisive constraint or altering a sign. A rejected proof, timeout or exhausted budget leaves the question open. If a counterexample survives decoding, keep the original version and witness before revising the claim.

Use [verify-exhaustive-search](../verify-exhaustive-search/SKILL.md) to audit distributed coverage and [certify-optimization](../certify-optimization/SKILL.md) when claiming that no better solution exists. A theorem extending a bounded result needs [develop-mathematical-theory](../develop-mathematical-theory/SKILL.md).

## Try a triangle

Can an independent set contain at least two vertices of a triangle? In the [problem](examples/problem.json), each positive pair requires at least one member. Together the three positive clauses require at least two vertices. Each negative pair forbids selecting both endpoints of an edge. Replay the [refutation](examples/evidence.json) from this skill directory with the same release of `engineering-mode` installed alongside it.

```sh
python3 -IB ../engineering-mode/scripts/science.py solve-constraints examples/problem.json examples/evidence.json
```

Five resolution steps establish `unsat`. To generate a certificate for a small instance, pass a separate evidence file containing `{"search":true}`. Replace the last clause in a copy of the problem with `[1,3]`. A new search now returns the counterexample `[1,0,1]`. See the [format and soundness argument](references/method.md).
