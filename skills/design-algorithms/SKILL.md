---
name: design-algorithms
description: Choose or replace an algorithm or data structure when exactness, scaling, parallel work or data movement matters. Establish a reference result, derive costs and check the proposed shortcut.
---

# Choose a computation that preserves the promise

Start with one input the caller can actually supply and a result the caller can distinguish. Define the eligible population, snapshot, ordering, tie rules, duplicate handling and failure behavior as relevant. For approximate answers, agree on error and confidence before selecting a shortcut. Keep an exact reference for small cases. If enumeration failed or stopped early, report that gap and justify any conclusion separately. Claim exhaustive coverage only with a complete count.

When a solver returns an allegedly optimal answer, use `certify-optimization` to check the objective gap. Use `verify-exhaustive-search` when an exclusion depends on coverage of a finite search.

## Find the work worth removing

1. Name independent dimensions such as population, requested output size, skew, query count and number of shards. Compare the simplest implementation with one alternative. Identify mandatory work such as reading an unindexed input or writing the result. Include index construction, maintenance and invalidation in the comparison.
2. Derive a bound from loop progress, a recurrence or an explicit count. Separate worst-case, expected and amortized costs. State the distribution or accounting argument each requires. For parallel code track total work and the longest dependent chain. Account for peak temporary storage, bytes transferred, synchronization and the largest partition.
3. Expose an invariant at the optimization boundary. Show why every discarded candidate, merged state or reused answer is safe to omit. Give an input that would falsify this argument. With several owners, use `compose-guarantees` to reopen consumers when a producer changes its ordering, snapshot or approximation.
4. Compare the actual caller result with the reference on small exhaustive or generated inputs and on a challenging shape such as one dominant shard. Count operations using an independent observer where possible. A single excess disproves a bound. Use `verify-contracts` for a universal proof, `check-refinement` for replacement behavior and `measure-performance` for measured gains. Use `optimize-kernels` when the algorithm is settled and the hot loop dominates.

Return the choice, reference, assumptions, cost derivation, distinguishing input and observed or proposed checks. Keep the simpler implementation when extra complexity has no demonstrated benefit.

If a change reuses previous answers, use `verify-incremental-computation` to exercise the invalidation rule, including an omitted candidate that becomes eligible.

## Rehearse exact selection across shards

For disjoint shards under one total order, a record outside its local top k already has k records ahead of it globally. Each shard may send its exact best k records in any order. A coordinator can then rerank at most k times the shard count. Coarse buckets followed by truncation can drop a winner before that final sort. Resolve the cutoff using the full comparator. Reconsider the argument if filtering or deduplication happens later.

Install this skill, `engineering-mode` and `compose-guarantees` side by side from the same release.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" design-algorithms
```

The [checker](scripts/check.py) takes a trusted policy with `scores` (1–32768 signed 64-bit integers indexed by zero-based ID), `shards` (1–1024 ID lists partitioning all records), `k` (1 through population size), and `tie` (`id-asc` or `id-desc`). Higher scores win. Facts contain `sent` (one observed ID list per shard, including empty ones) and `result` (final ranked IDs). It checks local and global membership, exact cutoffs, cardinalities and final order. The example exposes a lost winner within the transfer limit. Capture the complete input and actual messages independently. This checks the supplied selection and record counts only. Byte bounds and arbitrary input sizes need separate evidence.

The [Lean selection example](references/Selection.lean) gives the rank argument for local pruning under the same comparison. Check the implementation's tie rules, eligibility, shard membership and final result separately. For approximate scores, even two values on the same side of a threshold can reverse their order. Use the caller's reference scores for an exact ranking obligation.
