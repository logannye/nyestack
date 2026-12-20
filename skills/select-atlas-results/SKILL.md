---
name: select-atlas-results
description: Decide which recent Lean results in a private Research Atlas merit a paper. Require a replayed original theorem, a surviving priority case and a demonstrated broad consequence. Use map-prior-art for a single literature question.
---

# Choose a result worth a paper

The default outcome is **no nomination**. Choose the mathematical advance a reader outside the project would care about. A first formalization, a large dependency graph and many new declarations earn no priority by themselves. Never trade a weakness on one of the three questions below for strength on another.

## Establish the population

Follow the [private Atlas procedure](../engineering-mode/references/knowledge.md#connect-formal-work-to-the-private-research-atlas) for every research worker. Search the target, aliases, method and obstructions before evaluation. Record misses. Read the owner's instructions, check the live Atlas and compare with the last fully reviewed snapshot. Keep the report in authorized private storage.

```sh
atlas="$HOME/Workspaces/NyeStack Research Atlas"
tools="$HOME/.agents/skills/select-atlas-results/scripts"
python3 -IB "$atlas/atlas.py" check
python3 -IB "$tools/scan.py" "$atlas/catalog.json" \
  --since "$atlas/history/$baseline.json.gz" > "$private/changes.json"
```

Use a trusted, recorded snapshot ID for `baseline`. Without one, omit `--since` for a full inventory. A record added since a snapshot can describe old mathematics. Require dated project evidence for when the proof was established. For a calendar interval, check both endpoints against proof history and mark uncertain dates. Never infer recency from file times, catalog order or a search result.

- Reconcile the counts and IDs, including removals, changed evidence, linked records and held items. Check changed pins, roots and group metadata against project manifests. The [scanner](scripts/scan.py) resolves row indices within each snapshot. Its links are partial and may include analogies. Reopen prior nominations and affected consumers on changes, including new prior art or withdrawn support outside the graph.
- Inspect original contributions and batch manifests, including omissions and contradictory outcomes. Group renames, helper lemmas, corollaries and equivalent statements by the strongest claim actually implied. Look for a newly closed premise that makes an older theorem useful. Check existing manuscripts, public releases and the private review log to avoid rediscovery or splitting one argument across papers.
- Keep one private disposition per family with member IDs, versions, evidence, objections, review cutoff, next check and owner. Separate unexamined, rejected, deferred, already reported and nominated. Preserve the backlog when a budget runs out. Carry a cursor forward only with complete accounting. Revisit deferred cases when their blocker changes.

## Require three affirmative findings

For finalists confirm `--fact atlas-nomination` in the planner. Freeze the proposed statement and the consequence before assigning independent reviews. Use the [selection standard and case format](references/selection.md). Give each reader the question and premises before the proposed answer when possible. Record shared context, involvement and unresolved dissent with `challenge-research`. Open each specialist guide in the reviewing worker’s context. A single coordinator adjudicates the three findings on the same version.

1. **Did we prove exactly this?** Require provenance of the team's contribution, a clean independent Lean replay, a dependency and axiom audit, and an independent statement match. Check a nonvacuous instance and a stronger false neighbor. Hold open bridges. A conditional theorem can stand only for its precise implication.
2. **What mathematics survives comparison?** Try to derive the entire claim from the strongest earlier work, including combinations and alternate formulations. Require a specific residual contribution and a dated, reproducible priority search. An unresolved competing proof, routine consequence or formalization alone stops selection.
3. **What changes beyond the originating problem?** Require an independently important question, the best earlier answer and a checked implication that changes that answer. Remove the new result and try to recover the consequence. A promising application, an improved constant without a consequential threshold or another internal use is insufficient.

Run [screen.py](scripts/screen.py) for each prospective finalist. It can withhold inconsistent records. The integration owner must inspect the underlying evidence and independence. A valid form alone cannot establish any finding.

## Choose among survivors

Lead with one recommendation or explain why none cleared all three reviews. Compare survivors in pairs. Prefer a proved resolution or barrier affecting a broad class, then the size of the mathematical change relative to the best existing result, then the strength and reach of independent consequences. Use economy of exposition only to break a close tie. Show why the runner-up lost and what would reverse the order. Keep unresolved priority separate from proof debt and new mathematics.

Return the exact theorem, the nearest precedent with location, the surviving difference, the external consequence in one sentence and the strongest objection. Give the denominator, unreviewed scope and private case digest. A negative finding is useful. Never assert that no unpublished proof exists.

For a requested manuscript, pass only a selected, reviewed case to [write-lean-notes](../write-lean-notes/SKILL.md). Recheck the same claim and reviews on use. Keep evidence local, register research outcomes under the standing rule and withhold reuse if support or authority is missing. Selection grants no permission to disclose or submit.
