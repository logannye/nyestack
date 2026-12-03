---
name: check-refinement
description: Check whether a replacement preserves an existing contract and whether adjacent components' guarantees meet each other's assumptions. Use for optimizations, porting a model into code, and concurrent changes to a shared protocol.
---

# Check refinement

Name the contract, baseline and candidate revisions, and the observers whose behavior the contract constrains. Recover documented promises separately from accidental behavior. For new code, an executable specification or formal model can serve as the baseline.

1. State the obligations in the direction callers need. Every previously permitted input or history remains admissible. Every candidate result and observable sequence of effects is allowed by the contract, including errors and ordering. Check termination, progress, deadlines or resource bounds separately wherever promised. For a model and implementation, define how concrete states, events and internal steps map to abstract ones.

2. At each dependency boundary, check both directions of reliance. The caller must establish the callee's preconditions, and the callee's guarantees must supply what the caller needs next. Compose the candidate versions agents intend to ship. Include allowed mixed versions during rolling upgrades. Seek a small input, state or schedule that separates an allowed behavior from a violation.

3. Use the strongest applicable check and record its exact scope. A simulation proof needs corresponding initial states and matching allowed transitions, plus any required progress argument. Differential traces, property tests and bounded model checks provide evidence within the stated inputs or bounds. Compare against all allowed results where the contract permits nondeterminism. Replay a counterexample on the candidate where feasible.

For example, suppose both sides measure elapsed time on the same clock. The client can retry through hour 12, inclusive, and the server may forget an idempotency key starting at hour 48. Extending retries to hour 36 or reducing retention to hour 24 each preserves the guarantee that a permitted retry finds its key. Together the changes permit a duplicate effect at hour 30 if the original acknowledgment was lost. Exercise the same request before expiry, after expiry, and at the exact expiry boundary. Equal retry and retention windows are already unsafe under these boundary rules.

Deliver the obligation table with assumptions, witness traces or proof references, checked versions, and unresolved cases. State exactly which contract is preserved under which conditions. If an intentional change breaks an obligation, name the affected consumers and the contract version or migration they require.
