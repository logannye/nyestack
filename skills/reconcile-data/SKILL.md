---
name: reconcile-data
description: Decide whether an import, transformation or published dataset accounts for every required source unit. Trace missing, duplicated, misassigned and quarantined records against an independent inventory. Use verify-incremental-computation for the correctness of a refreshed result.
---

# Account for the original population

Name the claim first. “Every page was considered” and “the document is complete enough to publish” can have different answers. Choose a unit the consumer cares about, such as a source page, a case and version, or one line of an order. Use synthetic identifiers or protected local evidence in diagnostics.

## Establish the denominator before processing

- Obtain the expected population independently of the path under test. For example, take the page inventory from the original container before extracting text. A manifest built from successful parses cannot reveal a skipped page. Pin snapshot, scope, partitions, eligibility time and source version. If the inventory itself might be incomplete, leave completeness open.
- Specify the identity, multiplicity and immutable content of one unit. Include tenant and parent when keys can repeat. Distinguish a new revision from an identical retry and from conflicting content under one identity. Record how values, units and nulls are normalized. Validate decoding with `validate-boundaries`.
- State what may be filtered, merged, split, retried or quarantined. Name the authority for each exception. Keep zero values, deletions, unreadable inputs and missing records distinct.

## Reconcile in both directions

1. Read back the published result through its consumer. Match expected units to observed dispositions and trace every output back to authorized sources. Compare by identity, version, multiplicity and content. A count or sum can hide a substitution. For large runs, partition both sides by the same identity and account for every partition, including empty and failed ones. Report which partitions were sampled.
2. For a split, check the exact required children of each parent. For a join, count matches per side before aggregating. For a merge, compare the membership of each group and independently recompute the aggregate. Trace a mismatch to the first stage where it appears. Use `engineer-databases` for a disputed query or snapshot.
3. Report missing, extra, conflicting, duplicated, excluded and unresolved units separately. Give a minimal safe example, the owning stage and a specific repair. Keep publication on hold when a required item is only quarantined. Check the actual release path with `verify-journey` when a consequential change is in scope.
4. Replace one required unit with a duplicate of another. Confirm the observer catches the missing identity. Reorder valid inputs and replay a permitted retry. When checking a cache or derived view, pair this inventory with `verify-incremental-computation`. Two implementations can agree on an incomplete feed.

## Exercise the exact event inventory

Install this guide, `engineering-mode` and `compose-guarantees` from the same release.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" reconcile-data --inputs
```

The [checker](scripts/check.py) covers one immutable event per key and revision, in any arrival order. Pin `snapshot`, `expected` and a Boolean `allow_retries` in policy. Independently observe `snapshot` and `events`. Both lists use `[key, revision, value]`. A null value is a deletion that must itself arrive. A literal empty manifest declares an empty population. Omit no unknown partition to obtain one.

See the [joint example](../compose-guarantees/references/systems.md#check-a-derived-view) for limits and enrollment. Arbitrary transformation lineage, legitimate repeated business events and quarantine decisions need their own mapping or observer.
