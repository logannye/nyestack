---
name: audit-paper-claims
description: Audit a scientific manuscript, figure, theorem, report or abstract against its evidence. Identify unsupported statements and reopen affected conclusions when data, assumptions, analyses or citations change.
---

# Establish what this version of the paper can say

Pin the manuscript, supplement and artifact versions. Start with the highest-consequence claim. Split compound statements into their factual, mathematical and interpretive parts. Identify the population, comparison, units, direction, conditions and strength of language. “On these instances”, “on average over new tasks” and “for all inputs” require different evidence.

## Trace the support

1. Give each consequential statement a stable ID and source location. Link it to earlier claims and evidence. Include figure labels, captions, table cells, equations, abstract, limitations and downstream presentations. Record contradictions and open assumptions.
2. Recompute numbers from observations using the declared procedure. Check denominators, retries, selection, uncertainty, units, axes and exclusions. Use `analyze-research-evidence` for inference, `reproduce-research` for independent replay and `audit-data-exposure` for access that could have influenced selection.
3. Match theorem statements to the actual proof, including quantifiers, premises and constants. Keep finite tests distinct from general results. For citations, read the supporting passage in the exact version. Use `map-prior-art` for priority. Flag an inaccessible source or a conjectural step explicitly.
4. Challenge the implication with a case satisfying the evidence while contradicting the wording. Seek a stronger alternative explanation. Keep the narrowest useful statement the evidence defends. Separate observations, hypotheses, unresolved questions and recommendations.

## Follow a correction through the paper

If group weights change, redo the affected analysis. Recheck every dependent plot, caption and summary, including sentences whose numbers did not change. Leave a separate lemma intact if its premises are unchanged. Check omissions and new claims against the actual paper. An index cannot discover a sentence nobody registered.

Return the exact claim, supporting or conflicting evidence, limits, verdict, replacement wording and remaining check for each material discrepancy. A valid result may be negative. Preserve prior versions. Authors remain responsible for interpretation, attribution, required disclosures and any decision to submit.

Separate proof coverage, priority and transfer. Track a theoretical bound and an observed outcome as distinct claims. Freeze the decision rule before seeing outcomes. In the [paired decimal example](examples/transfer.json), the average gain reaches its target while one group regresses. Preserve that failure in the abstract and decision.

For a contested claim use `challenge-research` to assess the objection. The optional [review history](references/history.md) tracks assignments, replies, decisions and withdrawals against specific claim versions. Recheck related text with `write-research-papers` and the final artifacts with `prepare-research-submissions`. A reply alone leaves the objection open.

For a bounded replay, use the [local checker and examples](references/records.md). It recomputes two accuracy contrasts and detects changes to declared evidence and dependent claims. A current fingerprint says only that the tracked inputs still match the reviewed version.
