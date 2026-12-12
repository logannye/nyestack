# Change and operate a live database

## Move the data while preserving authority

Identify the authoritative representation and active writers at every stage. Include queued work, repair scripts, old clients and rollback binaries. Check the exact engine's locking, transaction support, rewrite cost, temporary space, log volume, replication impact and state after cancellation. Test the proposed change on a representative copy where authorized.

For a live conversion, explain how writes between the initial copy and cutover will be captured. Prove there is no gap between the snapshot and the first captured change, or choose a bounded write pause. A high primary key is not necessarily a commit position. Include deletes and updates to already scanned keys. Prevent a late copy from overwriting a newer value. Make batches resumable after an interrupted or repeated attempt and define when to pause on lag, blocking or resource consumption.

For example, a worker reads an old address, computes its delivery zone and stalls while a user changes the address. Writing that zone by ID can corrupt the newer row. Protect ordinary writes before scanning. Derive the zone from the current row atomically or require a matching row generation and version and revisit conflicts. Account for key reuse. Advance the durable checkpoint only with or after the committed batch.

Reconcile source and destination at a common logical point. Check keys in both directions, versions, values, deletions and critical relationships. Verify one complete user operation through the new reader. Switch authority once. After new writes, demonstrate how the old path can see all accepted changes before reverting. If it cannot, identify the last safe rollback point and the forward repair. Delay irreversible cleanup until old readers, restore paths and retention obligations are accounted for.

## Distinguish overload from failure

Trace one affected request and compare it with an unaffected one. Inspect arrival rates, active versus waiting sessions, pool queues, oldest transactions, lock holders, I/O, log growth, replication lag and maintenance work. Check for a common cause and the cost of the proposed mitigation elsewhere. Extra connections can move waiting from the pool into the engine. Give an observable stop condition and a safe reversal for any intervention.

## Establish recoverability

Name the acknowledged work that may be lost and the time by which service must recover. Identify the restore inputs, log coverage, dependency versions and access needed. Verify an unbroken recovery chain from a usable base to the required point. Bound how much recent data may be lost and how long the application may be unusable separately. Check corruption or erroneous deletion as well as node loss. A replica may carry the same error.

Use an isolated destination with external effects disabled for authorized rehearsals. Reconcile acknowledged operations against an independent ledger, check application-level reads and new writes and measure time through usable recovery. Keep surviving later records separate from proof that earlier records survived. For retention or erasure changes, trace derived copies, indexes, logs, caches and restore procedures within the applicable policy. Report gaps instead of asserting compliance.
