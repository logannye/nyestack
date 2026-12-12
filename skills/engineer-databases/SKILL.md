---
name: engineer-databases
description: Choose, design, tune or operate a database. Use for query correctness, keys and constraints, transaction isolation, indexes and plans, live backfills, replication or restore decisions. Skip callers that only use an unchanged data API.
---

# Follow a fact through the database

Identify the decision and the smallest piece of evidence that could change it. For a narrow query, stay on that path. For a system review, start with the fact whose loss or misinterpretation would matter most and the workload most likely to exhaust a resource. They may be different.

## Reconstruct the promise

- What does one record represent? Identify its key, scope, units, valid states, lifetime and authoritative owner. Who may read or change it? What should a caller see immediately after success, after a competing write and after recovery?
- Trace one real operation from the caller through the driver, pool or ORM to the actual statements, bindings, transaction and chosen copy of the data. Include background writers, imports and repair paths that can invalidate a claim. For a proposed design, label the missing evidence.
- Establish the relevant engine, version, extensions, deployment, schema, indexes, isolation, durability and session settings. Check the actual environment against migrations and configuration when possible. Verify version-sensitive behavior in the matching documentation. Never assume two engines or two connections supply identical guarantees.

## Explain the mechanism

Name what makes the result correct today. Show one concrete history, input or failure that would break it without that protection. Check the nearest valid case too. A database accepting a statement does not establish that the application can safely rely on the result.

For a write, locate the authoritative decision and the acknowledgment boundary. Check which writer could bypass it, whether a retry repeats an effect, and what happens if the commit succeeds but its reply is lost. For a read, specify row membership, multiplicity, order, freshness and any permitted approximation. When order affects a result or its cost, spell out the keys, directions and tie breaker. Show how the index, cursor or stopping rule implements that order. Verify the answer independently of the candidate query. Check a consequential read using the intended role and route.

For a new design, derive the smallest adequate storage model from the promises and dominant access patterns. Give the existing store a fair comparison. Explain what a second store buys, who repairs divergence, and how to rebuild or retire it.

Before a live conversion, identify the writer during every phase, the point at which copies agree and how to preserve subsequent writes on rollback. A matching count alone can hide missing keys or altered values.

For end-to-end import coverage use `reconcile-data`. For projections or application caches rebuilt from changes, use `verify-incremental-computation` to compare each promised read with a fresh reference at the same position.

## Load only the relevant detail

Open the applicable reference relative to this skill. For a delivered brief without access to the files, use the checks above and identify any detail still needed to settle the decision.

- [Model and transactions](references/model-and-transactions.md) for choosing a store, encoding invariants, tenant boundaries, concurrent writers or consistency semantics.
- [Queries and physical work](references/query-and-storage.md) for query correctness, plan interpretation, indexes, partitioning, analytical scans, vector retrieval or saturation.
- [Evolution and operations](references/evolution-and-operations.md) for schema changes, live backfills, incidents, retention, replication, cutovers and restore decisions.

## Make a recommendation a maintainer can check

Compare the incumbent and the smallest credible change on the same useful work. Count the cost to the most affected reader, writer and operator. Identify the new limiting resource or failure mode. Prefer keeping the design when the gain does not justify the burden.

Lead with the decision. Give the evidence, the mechanism protecting correctness, the strongest counterexample checked, the remaining uncertainty and the next discriminating test. For a lasting change, identify a signal and threshold for reconsideration. Distinguish proposed, measured and verified results. Say which engine, revision and data shape the evidence covers.

Use the project's other guides for separate decisions. Examples include `architect-systems` for ownership across services, `design-concurrency` for a conflicting schedule, `measure-performance` for a measured comparison, `migrate-interface` for mixed-version callers and `rehearse-recovery` for a timed restore. Open only those that apply.

Respect the requested scope. Prefer supplied evidence, sanitized fixtures and isolated copies. A query plan command can run the statement. Check effects and cost before executing anything. Keep records, parameters and credentials out of shared output. A review grants no authority to query production, change schema, move real data or run a failover.
