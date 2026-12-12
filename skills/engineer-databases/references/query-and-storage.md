# Diagnose a query or physical layout

## Establish the answer first

Write the intended result in terms of business keys. Use an independent small oracle or a trusted simpler computation. Check missing matches, repeated values, empty groups, nulls, ties and boundary timestamps where relevant. If joining two one-to-many relations, trace one parent with multiple children on both sides. Compare per-key amounts and membership. Equal row counts or equal grand totals can conceal compensating errors.

For replacement records, resolve the version visible at the requested cutoff before filtering by mutable attributes. Include a record whose newest version moves it out of the result. For derived results, identify the source revision, transformation and refresh position so an older result can be reproduced or explicitly retired.

For a paginated read, establish a total order and use every ordering component in the cursor. Test ties across pages. Decide what inserts, deletes and updates between pages are allowed to do. A deterministic order alone does not freeze the data.

For example, consider a feed ordered by `stamp DESC, id ASC` with non-null keys and a unique ID. After `(8, 3)`, rows at stamp 8 must have IDs greater than 3. Every older stamp qualifies regardless of ID. A simple less-than comparison on the pair reverses the ID test. For an index recommendation, separate the columns fixed by equality from the ordered suffix. Show whether the scan supplies the entire order and where it can safely stop.

For approximate search, freeze the corpus, embedding version, metric, eligibility rules and tie handling. Compare each query with exact search over eligible records from that same snapshot. Use the number of expected eligible neighbors up to the requested limit as the denominator. Report empty eligible sets separately. Check for ineligible results, duplicate IDs, short responses and recall by filter selectivity alongside latency. Filtering a fixed candidate set afterward can drop the nearest eligible items.

## Locate the expensive work

1. Bound the operation. Include statement count per caller operation, connection checkout, queueing, lock waits, execution, row transfer and decoding. Compare common and worst relevant parameter values. A fast individual query can still be issued once per displayed item.
2. Start with a saved or estimated plan. Run statements only in an authorized environment with appropriate limits. Compare estimated and observed rows at the first material divergence, including loops and any per-loop reporting convention. Inspect rows discarded, pages read, buffers, temporary writes, sorts, spills, network exchange, pruning and skew when available. Do not add overlapping parent and child times.
3. Test one explanation. Distinguish stale estimates, correlated values, cached plans, missing access paths, contention and oversized results. State what observation would falsify it. A full scan can be the right choice when most records are needed.
4. Derive the physical change from the predicate, join and ordering pattern. For an ordered index, reason about equality prefixes, range bounds, order, tie breakers and coverage. Check whether a partial index predicate can be established for the actual bindings. Consider write fan-out, redundancy, update frequency, working set and build impact.

## Check what moves elsewhere

For analytical systems, count scanned columns, rows, bytes and shuffle, including refresh and late correction costs. For log-structured storage, examine compaction debt and read, write and space amplification. For partitioned data, project load per hot key or range and the fan-out of the important read. Check the secondary indexes for the same skew. For vector indexes, price rebuilds and freshness alongside recall and serving cost.

Recheck results under the same workload and a less favorable distribution. Report observed changes to read work, write work, storage and behavior separately. An attractive plan is a hypothesis until the actual caller and workload are measured.
