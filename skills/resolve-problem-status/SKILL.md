---
name: resolve-problem-status
description: Decide which version of a mathematical problem remains open, disputed or subsumed. Check named variants, aliases and partial resolutions before assigning discovery work.
---

# Resolve the precise open question

Start from the earliest precise statement you can locate. Preserve source, version, page or theorem number, names and search date. Treat a list entry as a lead. Split compound questions, keeping a pointer from every occurrence to each resulting statement. Write down the base theory, quantifiers, domains and exceptional cases. Give each variant an ID that survives a change of display name.

1. Independently formulate the question before looking at proposed proofs. Match papers and corrections by conclusion and assumptions using [prior art](../map-prior-art/SKILL.md). Check papers citing the result, formal statements, errata and withdrawals. Record limits on retrieval.
2. For each source draw an implication from the result it actually establishes. Mark which parameters it covers. A stronger conclusion under stronger hypotheses can be incomparable. Require a justification in each direction before merging variants. Keep the smallest separating example.
3. Distinguish an announcement, a disputed argument, a published result and a replayed proof. Record who evaluated the match. An unsuccessful search supports a dated search report. It cannot establish that no proof exists.
4. Choose an assignment for the residual statement. A resolved case can become a reconstruction or missing formalization. Hold contested cases for independent [challenge](../challenge-research/SKILL.md). Reopen status and downstream novelty claims on correction. Retain a valid formal theorem at its actual type.

## One entry with five parameter values

Run `python3 -IB scripts/example.py` here. The [synthetic reports](scripts/example.py) cover 2 through 4 with a positive claim and 4 through 5 with a negative one. Preserve both reports at 4 and leave 6 unassessed. Neither a majority vote nor the union of the ranges settles the original universal question.

Return the versioned statement, scoped source decisions, residual target, objections and next check. Give parallel readers the same source snapshot and compare their formulations before [planning reductions](../plan-proof-reductions/SKILL.md).

See the [mathematics guide](../engineering-mode/references/mathematics.md) for related decisions and the shared handoff.
