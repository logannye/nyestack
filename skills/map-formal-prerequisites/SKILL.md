---
name: map-formal-prerequisites
description: Inventory formal prerequisites, pinned imports and adapters before formalizing a theorem. Separate unavailable definitions from mismatched types and missing side conditions.
---

# Find the first formal library gap

Write a minimal file stating the target in the intended foundations. Fix the prover version, package lock, import environment, universe levels, permitted axioms and notation. Start with the smallest example using each definition. If the target itself cannot be stated, save the first missing construction.

- Search the pinned library by elaborated type, notation, equivalent normal forms and the names of neighboring results. Include alternate namespaces, coercions, instances and changed binder order. A search miss is scoped to the version and queries.
- For each candidate, try a small term consuming it at the required type. Separate definitional equality, a conversion with proved side conditions, and a new theorem. Verify that transporting structures preserves every hypothesis. A lemma over a field may divide where a ring result cannot.
- Compile the smallest successful import set independently. Inspect dependencies of any imported result that the trust policy may exclude. Record declaration, location, normalized type, exact adapter, remaining goals and reproducible import failure.
- Build shared prerequisites once in dependency order. Prefer a small reusable lemma over introducing an entire theory into the target. Recheck consumers after changing a definition or lock. Pass fixed goals to [proof search](../search-formal-proofs/SKILL.md).

## Distinguish four outcomes

Run `python3 -IB scripts/example.py` here. The [toy inventory](scripts/example.py) uses labels in place of actual types. Addition is available directly, cancellation requires a nonzero term, halving has the wrong structure and classification was not located. Supplying nonzero repairs only cancellation. In a real project attach elaboration evidence for each judgment. An inventory cannot establish library completeness.

Return the shortest reusable import path, unresolved prerequisites and which reductions depend on them. A solo agent can start with one adapter. A coordinator can assign shared definitions to one owner and unblock consumers on the accepted revision.

See the [mathematics guide](../engineering-mode/references/mathematics.md) for related decisions and the shared handoff.
