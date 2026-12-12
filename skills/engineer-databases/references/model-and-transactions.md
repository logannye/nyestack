# Choose a durable representation

## Work backward from operations

List the few reads and writes that dominate cost or correctness. For each, identify lookup or range keys, ordering, expected rows and bytes, latency or freshness requirement, and the boundary that must change atomically. Include the largest tenant, a common case and one adversarial distribution. Derive storage and growth from live records, history, indexes, copies and retention. Give estimates in units a maintainer can verify.

Compare a relational transaction, document or key aggregate, embedded store, columnar layout or specialized index only when the workload gives a concrete reason. Check where the design would need joins, scatter reads, cross-partition coordination, copying, replay or operator intervention. A derived store needs a source of truth, a version or position for updates, a freshness policy and a rebuild path. Decide whether a stale answer is allowed during a rebuild.

## Make illegal states difficult to represent

- State the grain of a record and the scope of identity. Decide how nulls, missing fields, duplicates, time zones, precision, collation, soft deletion and reuse affect equality and references. Separate event time, effective time and ingestion time when corrections can arrive late.
- Put each rule where all relevant writers must respect it. Check constraint scope, enforcement settings, validation of old data and timing within a transaction. For stores without a suitable constraint, name the conditional operation, single owner or reconciliation rule and its exposure window.
- Check the actual application identity and tenant context on reads, writes and pooled connection reuse. Test with synthetic identities that share local identifiers. Keep referential integrity and access rights as separate checks.

Example. A task can point to an existing project while carrying a different tenant. A foreign key on project ID alone can permit this. For a mandatory relationship consider non-null tenant and project keys referencing a unique parent pair. Verify enforcement from a second connection, rejection of the crossed pair, acceptance of a legal pair and whether the application can read only its own rows.

## Trace a competing history

Write down the reads, decision, writes, commit, reply and next read for two overlapping operations. Identify what each snapshot can see, which keys or predicates conflict and how the engine resolves the conflict. Include an absent row when two sessions can both observe absence. A transaction label alone cannot settle the outcome.

Where authorized, coordinate independent sessions on the target engine. Inspect committed rows and durable effects after a conflict, cancellation or reconnect. Separate retries of the same operation from two distinct valid requests. Check whether the entire logical decision must be retried, what identifies a duplicate and how an uncertain result can be reconciled. For distributed reads, state what timestamp, version or route makes a freshness promise true.
