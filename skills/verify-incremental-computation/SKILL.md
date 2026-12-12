---
name: verify-incremental-computation
description: Decide when a cache, index, materialized view, compiler pass or checkpoint can safely skip recomputation. Check invalidation, late updates, deletes and replay against a clean rebuild at the same cutoff. Use reconcile-data for missing source inputs.
---

# Establish when work can be skipped

Start with one observable answer and the change that could make it stale. For example, validating the two IDs in a cached top-two list misses a third record whose score has just risen above both. Include dependencies that decide membership, absence and ordering.

## Define the reference result

1. Pin the inputs a fresh computation can use, including configuration, transformation version, eligibility, permissions, precision and tie rules where relevant. For historical queries distinguish **when a fact applies** from **when it became known**. Freeze the knowledge cutoff on both paths. A future correction must not leak into a historical answer.
2. Choose the observation points. A synchronous cache may promise equality after each commit. A delayed projection may promise a coherent snapshot within a specified lag and eventual catch-up. Require a trustworthy progress marker for each partition. Compare at the same logical point, then check freshness separately. A matching old view alone cannot establish timeliness.
3. Start a reference path with clean state and no shared derived cache. Recompute from authoritative inputs using a simpler implementation where possible. Confirm the source inventory with `reconcile-data` when completeness matters. A rebuild from the same damaged feed can reproduce the same error.

## Challenge the invalidation rule

- Trace what each reused answer depends on. Include negative lookups, ranges, joined parents, schema and format changes. For each mutation, justify why every omitted recomputation is harmless. For a compiler, change a transitive input without editing the final unit. For a search index, add an eligible winner and remove an existing one.
- Replay a correction, an older arrival after deletion, an identical retry and a restart around the checkpoint. Reuse deletion history until every permitted producer, backup and delayed replay is past the old version. Reject conflicting values under one immutable revision. Use `verify-protocol` for disputed interleavings and `verify-failure-atomicity` for durable publication.
- Compare keys, versions, values and any promised order or effects at **each** required observation. Keep the shortest failing prefix and a nearby valid reorder. A later repair does not erase a bad answer already served. A missing observation leaves that point open.
- Report the first divergence, invalidation or fallback rule and untested premises. Count work redone separately from correctness. Require `measure-performance` before claiming a speedup. A full rebuild is a valid fallback when its cost is acceptable.

## Exercise a versioned projection

Install this guide, `engineering-mode` and `compose-guarantees` from the same release.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" verify-incremental-computation --inputs
```

The [checker](scripts/check.py) reconstructs the greatest revision per key from each observed event prefix, then hides deletions. Pin `snapshot` and increasing delivery counts in `cuts`. Supply `snapshot`, ordered `events` and `views` with one independent readback per cut. The [joint example](../compose-guarantees/references/systems.md#check-a-derived-view) checks source coverage as well.

The [Lean model](references/Replay.lean) addresses revision selection under immutable payloads. Neither the model nor the bounded checker establishes completeness of the observed history, timing, storage durability or correctness of an arbitrary application. Use `verify-contracts` to connect a stronger claim to its actual implementation.
