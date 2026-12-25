---
name: search-formal-proofs
description: Close one pinned theorem with library search, specialization and bounded tactics. Return replayable source or exact residual goals without changing the statement.
---

# Search for a proof of a fixed declaration

Start with an independently specified declaration and fixed import environment. Preserve definitions, options, permitted dependencies and the elaborated goal. Resolve uncertain imports through [formal prerequisites](../map-formal-prerequisites/SKILL.md). A missing premise may justify another theorem, never an invisible edit to this one.

1. Reproduce the goal with the smallest imports. Try definitional reduction, exact library matches, specialization and short conversions. Check every side condition. Save the first goal that cannot be discharged.
2. Set time, depth and branching limits. Split by distinct, justified transformations or tactics. Memoize only identical local contexts and goals with matching revisions. Do not conflate two goals with different implicit instances. Reserve time for replay.
3. Minimize the proof and replay the complete declaration in a clean environment. Pass it to [formalization](../formalize-mathematics/SKILL.md) and [dependency review](../audit-proof-dependencies/SKILL.md). Recheck the statement separately. If search stops, return tried branches, remaining goals and a distinguishing failure. A timeout cannot refute the goal.

## Bounded implication search

Run from this directory with the same release of engineering-mode and formalize-mathematics.

```sh
problem=../formalize-mathematics/examples/problem.json
work=$(mktemp -d)
python3 -IB scripts/search.py "$problem" --depth 2 > "$work/term.json" &&
python3 -IB ../engineering-mode/scripts/science.py formalize-mathematics "$problem" "$work/term.json"
```

For a second check with Lean 4.37.1, use the generated term with the existing exporter.

```sh
python3 -IB ../formalize-mathematics/scripts/export_lean.py "$problem" "$work/term.json" > "$work/Chain.lean" &&
lean -DwarningAsError=true "$work/Chain.lean"
```

Compare the printed atom mapping and theorem in `Chain.lean` with the original problem. The example needs no axioms.

The [searcher](scripts/search.py) finds P → R from P → Q and Q → R. Depth one leaves the goal open. It takes up to 64 atomic or single-arrow premises and one such goal in the existing problem format. It searches breadth first using hypotheses, one optional introduction and at most 39 applications. Exit 0 emits a candidate term, 1 reports an unresolved goal and 2 rejects invalid input. The checker independently derives the term. The meaning of each proposition still requires a mathematical argument.

See the [mathematics guide](../engineering-mode/references/mathematics.md) for related decisions and the shared handoff.
