---
name: audit-proof-dependencies
description: Trace a compiled theorem through definitions, local hypotheses, generated declarations and foundational axioms.
---

# Trace a proof from its compiled declaration

Start at a fully qualified theorem in a clean build. Record the prover, library revisions and exact source hashes. Extract the elaborated statement with implicit instances. Inspect structure fields and definitions behind every bundled hypothesis. An assumption named Valid may contain the desired estimate.

Walk constants used by both type and proof, including generated helpers and opaque imports. Record any inaccessible proof bodies as trust boundaries. In Lean compare the union against the per-theorem axiom report. Separate logical foundations, project axioms, unproved placeholders, native computation and local hypotheses. A clean axiom report cannot discharge a binder.

Retain the directed edges to named results, an inventory of external trust and a separately readable premise map. Invalidate downstream evidence on a premise or definition change. Challenge the pipeline with a concealed extra axiom two steps below the root and a neighboring ordinary lemma. Require the first to be detected even if its consumer still compiles.

Report exact root coverage and distinguish an observed dependency from a logically necessary assumption.
