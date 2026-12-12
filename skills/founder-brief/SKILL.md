---
name: founder-brief
description: Synthesize selected parallel engineering workstreams into a current founder briefing with deduplicated decisions, options, owners, and consequences. Use for a checkpoint, handoff, or return to active work.
---

# Brief the founder

Identify the requested workstreams and the founder's last relevant decision or checkpoint. Reconstruct what changed since then from the selected reports, issues, run results, and PRs. Recheck live state when the tools and permissions allow it. Mark the age and source of facts you could not refresh.

For an interrupted run, use `record-decisions` to reconcile the checkpoint against current ownership, worktree, revision and receipts. Identify the last confirmed result and the first safe next action. If a receipt is missing, have the operator reconcile the original delivery before any retry. Surface only the unresolved choice that needs the founder. Include a discarded option when it would prevent repeating failed work.

Group reports by the decision needed. Several branches can be waiting on the same policy choice even if workers describe it differently. Preserve genuine disagreements, identify their consequences, and surface any unsupported claims. Distinguish a decision for the founder from an engineering task someone already owns.

Apply a standing decision only after confirming its owner, current revision, scope and any exceptions. Link resolved duplicates to that decision and list affected work. Batch the remaining shared question at the next useful checkpoint unless a real deadline requires an earlier answer. Give the founder the material exception and what depends on it. Leave independent authorized work running. A previous technical recommendation or missing reply cannot authorize a new action.

Lead with pending decisions, ordered by consequence and genuine timing constraints. For each, give the responsible person, the affected work, realistic options, and what each option enables or costs. Recommend one with the reason and point to the evidence. Include a deadline only when there is an actual dependency or commitment. Follow with a short account of completed changes and residual risks. When nothing needs the founder, say so plainly.

For example, five branches could depend on the same retention-policy choice. Present one decision naming all five affected branches. If a PR mentioned in an older report has since merged, update its status and remove the obsolete request. The founder should be able to answer each remaining question without rereading the worker transcripts.

When evaluating a change to briefing frequency, review a sample against the decisions the founder actually owned. Count interruptions, duplicate requests, decision delays or misses, and actions taken without authority. A quieter inbox can conceal a missed decision.
