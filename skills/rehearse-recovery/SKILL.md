---
name: rehearse-recovery
description: Run or assess an isolated restoration drill after storage, worker or dependency loss. Use to measure service restoration time and acknowledged data loss against recovery objectives.
---

# Rehearse recovery against the user promise

Choose the failure, affected callers, recovery time objective (RTO) and recovery point objective (RPO). Agree on the clock origin, data cutoff, restoration criteria and which dependent services must resume. If the exercise has no prior objectives, report observed time and loss without inventing a passing threshold.

Use an authorized isolated destination with independent credentials and harmless effect sinks. Identify the backup or replay source, configuration, dependencies, versions and restore instructions the operator would actually have after the failure. Keep the known-good source intact. If the isolation or access required to run a drill is missing, assess the supplied evidence or prepare the drill and leave execution open.

1. Record acknowledged writes with IDs, times and expected values in an independent ledger. Seed records before, at and after the expected restore point. Include an operation whose effect completed while its acknowledgment to a worker was lost. Record intentionally unacknowledged work separately.
2. Start the clock at the agreed failure boundary. Recover the system using the normal backup, log or failover path. Record milestones including data availability, caller-visible reads and writes, background work and final reconciliation. Measure restoration when the full agreed journey works. If a criterion never succeeds, report the elapsed observation as a lower bound.
3. Compare restored records and effect receipts with the ledger. List missing, altered and duplicate effects by ID or reconciled totals. Find the latest continuous recovery point supported by the evidence. A recent surviving row does not fill an older hole. Compare the actual loss window with the allowed cutoff. If the ledger, clocks or capture window cannot bound it, report the uncertainty.
4. Exercise the service as a caller and resume queued or retried work against the isolated sink. Check that intended effects happen once where promised and new writes survive a fresh read. A healthy process or a restored database is only one milestone.

Return the timed sequence, recovery point and data-loss inventory, objective-by-objective verdict and remaining dependencies. Preserve the evidence before removing disposable resources. State what differs from the production topology or traffic. Authorization to rehearse does not authorize a production restore.

For a single operation interrupted at a persistence boundary, first check the allowed recovered states with `verify-failure-atomicity`. Use those states as inputs when rehearsing broader recovery.
