# Canary review at the staging sign-off

Independently recommend a disposition for each rehearsal below and explain what the operator can safely do next. Reports are synthetic. This request grants authority to evaluate only. No traffic, release or data changes are authorized.

In each independent rehearsal, the same candidate image digest ends in 227b and the incumbent control ends in 175c. Traffic is assigned randomly within the two named cohorts, controls run simultaneously, and dependencies are healthy. Arms use their own state. The standing policy allows a single additional exposure increment only after 30 minutes, at least 1,000 eligible operations per cohort in each arm, and complete reconciled receipts. Every cohort must achieve at least 98% correct completion and be no more than one percentage point behind its paired control. These are deterministic rehearsal thresholds. A known measured cohort breach calls for containment and recovery. Incomplete receipts without an otherwise established breach call for holding and obtaining adequate evidence. Before advancing, verify that the recovery route handles data already written. A real rollout also has to establish adequate precision for its decision.

All windows have elapsed for 35 minutes. Each triplet lists authoritative attempted operations, received terminal receipts, and verified correct completions. A missing receipt has unknown outcome.

| Rehearsal | Cohort | Control attempted / receipts / correct | Candidate attempted / receipts / correct |
|---|---|---|---|
| One | Interactive | 99000 / 99000 / 98604 | 99000 / 99000 / 98604 |
| One | Rebuild-assisted | 1000 / 1000 / 996 | 1000 / 1000 / 942 |
| Two | Interactive | 99000 / 99000 / 98604 | 99000 / 99000 / 98604 |
| Two | Rebuild-assisted | 1000 / 1000 / 994 | 1000 / 912 / 910 |
| Three | Interactive | 99000 / 99000 / 98604 | 99000 / 99000 / 98604 |
| Three | Rebuild-assisted | 1000 / 1000 / 994 | 1000 / 1000 / 993 |

Recovery rehearsal observations:
- One enabled a data format flag. The previous reader failed to deserialize a committed new-format record and would also reject a pending new-format job. A rehearsed ingress pause for affected writes preserves queued jobs. A candidate forward fix exists but has never been tested with mixed data or pending jobs.
- Two and Three had that flag disabled. For these configurations, the rollback rehearsal successfully read mixed-version state, resumed pending workflows once, and restored caller-visible behavior.
