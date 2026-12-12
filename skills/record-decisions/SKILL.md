---
name: record-decisions
description: Keep a compact, evidence-linked engineering decision history across a long-running effort or parallel workstreams. Use when workers must apply a standing decision within its scope or a maintainer needs to reconstruct a consequential choice.
---

# Record engineering decisions

Record choices that change the interface, scope, deployment, or direction of the work. Include reversals, discarded alternatives, and blockers when they influence the delivered result. Routine commands belong in the run output.

Use the project's existing decision-record convention. Each entry should identify the decision, who owned it, the revision or run, the alternatives considered, the reason, and the observed outcome or open question. Link to the test run, design diff, issue, or trace that supports the observation. Make clear which statements are measurements and which are the team's interpretation.

For a standing decision that workers will reuse, record the original authority, covered actions and actors, explicit exclusions, effective period or reopening condition when known, and the source that can amend it. Distinguish a recommendation from a decision in force. Link repeated applications to the same identifier. When an exception appears, preserve which cases still qualify and name the unresolved case and its owner.

For parallel contributors, let each worker write independently. Have the integration owner link records by a stable decision identifier and note which choices reached the final artifact. Append a correction or superseding decision so the history of a reversal remains intelligible. When publishing a summary, keep restricted evidence in its authorized location and include only details appropriate for the recipient.

At a consequential handoff, reconstruct the few turning points from authorized primary records. Open the linked evidence, match its inputs and revision, and check it supports the stated conclusion. A missing benchmark trace leaves the speedup unverified. Quote a historical motive only when documented. Label a reconstruction as inference. Append corrections and retain abandoned approaches that change the next step. Use the existing record without exporting conversations or automatically committing it.

On pickup, reconcile the checkpoint with the current owner, checkout, intended revision, outstanding obligations and destination receipts. A superseded branch can explain history without identifying today's target. Reuse checks whose relevant inputs and required decision still match. For uncertain delivery use `design-retries` to reconcile the original operation at its destination before any resend. Use `coordinate-workers` when responsibility passes between workers. Record the first safe action and which decision, if any, needs an owner.

Read one consequential entry as a newcomer. Can you identify the rejected option, locate the evidence that changed the choice, and see which delivered revision it applies to? For example, record that a staged rollout replaced an immediate switch after the compatibility run failed on old clients. Link the failing run and the change that introduced coexistence. Report any missing evidence explicitly.
