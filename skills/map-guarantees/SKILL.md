---
name: map-guarantees
description: Map a system's promised behavior to implementation paths, assumptions, and verification evidence. Use when designing a subsystem, auditing existing assurance coverage, or discovering new routes into protected state.
---

# Map guarantees

Pick a revision, configuration, and boundary a reader can locate. Start with a promise a user or downstream component relies on. Give it a stable ID and phrase it as an observable property. For example, “confirmed reservations for a flight never exceed its capacity” identifies both the state and the condition to check.

1. Find every in-scope entry point and writer that could affect the property. Follow public handlers, background jobs, repair commands, migrations, and direct storage access where applicable. Use the repository's route registry, job configuration, schema, or call graph to enumerate paths. Record how the inventory was built and which paths might escape it. For new designs, mark proposed paths and checks as planned.

2. For each path, record the guarantee ID, concrete entry point and writer, caller obligations, environmental assumptions, and evidence needed to discharge the obligation. Link the versioned check and its last result. Distinguish implementation proof, model proof with an open implementation link, bounded exploration, tests, and unchecked claims. A check that covers one writer does not clear its peers.

3. Test the inventory mechanism in a disposable fixture. Confirm it recognizes a known mapped reservation writer. Introduce an unregistered repair command that inserts into the same table. Verify the audit flags the new path even if the reservation tests still pass. If discovery relies on manual review, identify the missed path and document the limit.

Keep the map and its discovery rule under version control. Give each consequential guarantee an owner, the stages where it matters, an independent observer and the inputs that invalidate previous evidence. Tie its ID to the project's executable checks. Path patterns can select known inputs, but a moved or indirect writer may require graph discovery or an explicit added obligation. When implementing a CI check, rerun discovery on the merge candidate and flag newly discovered writers or removed mappings until someone records how their obligations are handled. For a read-only audit, describe the check and the paths it would miss.

On a route, writer or access change, compare the old and current inventories by guarantee ID. Trace aliases and indirect writes. Account for new and retired paths, including old clients still in use. Reopen only the obligations whose inputs or coverage changed. Use `verify-journey` to compare the revised map with actual driver actions. Keep paths blocked by permissions distinct from paths nobody tried.

Deliver counts with denominators for inventoried paths and obligations by evidence class. Report unknown routes, stale evidence, and assumptions separately. Claim completeness only over the enumerated boundary and discovery method. List the smallest next check for each consequential gap.
