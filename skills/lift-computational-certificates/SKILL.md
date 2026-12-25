---
name: lift-computational-certificates
description: Prove how a checked external computation implies the original mathematical theorem. Separate encoding, coverage, certificate replay and the final lifting lemma.
---

# Lift a computational certificate to the source claim

For a [semidefinite bound](../certify-optimization/references/semidefinite.md), prove the map from physical states into the relaxation and the direction of the transferred inequality. A feasible matrix may lack a physical realization.

Write the original target, encoded predicate, decoder and permitted trust assumptions first. Keep certificate data separate from the checker. A trusted computation on a relaxation may answer a different question.

If the checker covers sizes only up to a cutoff, keep its conclusion at that scope until the [descent argument](../analyze-minimal-counterexamples/references/cutoffs.md) or another general proof is established.

- For existence, decode one witness and verify every original constraint. For exclusion, prove that every original counterexample would yield an encoded counterexample. For a count, establish the multiplicity of each fiber, including auxiliary variables and stabilizers. For an optimum, supply feasibility and an opposing bound over the full admissible set.
- Check the certificate with a small independently justified verifier. Inspect exact units, rounding and omitted branches. Use [symmetry reductions](../justify-symmetry-reductions/SKILL.md) and [finite coverage](../verify-exhaustive-search/SKILL.md) where needed. Delete a class or corrupt the witness and reproduce the rejection.
- Formalize the required direction of the bridge. Prove checker soundness and verify the supplied data inside the prover, or reconstruct a proof that bypasses the external computation. Mark any external trust and unresolved link explicitly. Reopen the proof if the encoding or checker changes.

## Two colors on six vertices

Run `python3 -IB scripts/example.py` here. The [enumeration](scripts/example.py) checks all labeled colorings. Twelve on five vertices avoid monochromatic triangles. None on six do. Recoloring the edge (0,4) of the five-cycle with the color of its diagonals creates a monochromatic triangle on (0,2,4).

With a trusted Lean 4.37.1 binary run `lean -DwarningAsError=true references/Ramsey33.lean`. The [proof](references/Ramsey33.lean) reconstructs the lower witness and proves the upper bound by a separate argument about a vertex and its five neighbors. Every undirected edge is read in increasing order. Every coloring extends to that table, with arbitrary entries elsewhere. Allowing repeated vertices makes even the five-vertex assertion trivial. The declaration `separates` proves the distinction.

Return the exact theorem, data and checker revisions, verified domain, bridge, trust and outstanding assumptions. Keep the independent upper proof distinct from any claim about the Python enumerator.

See the [mathematics guide](../engineering-mode/references/mathematics.md) for related decisions and the shared handoff.
