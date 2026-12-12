---
name: verify-failure-atomicity
description: Determine which complete state survives interruption during a write, checkpoint, migration or resource transfer. Use for partial persistence, acknowledgment and repeated recovery. Use rehearse-recovery for service restoration objectives.
---

# Verify what survives an interruption

Choose the caller whose acknowledgment matters. Define the unit that must change together, including indexes, manifests, metadata and externally visible effects. Identify the old state, intended new state and any permitted intermediate result. Distinguish the durable commit, sending a reply and the caller receiving it.

## Build the failure matrix

1. Enumerate where the operation can stop in the actual implementation. Include publication, persistence barriers, cleanup and recovery itself. Name which failure class each cut represents. A process exit can leave the operating system's write cache intact. Require separate evidence for power loss, device failures and storage ordering.
2. Obtain the permitted states at each cut from the caller contract and the storage guarantees. For database semantics use `engineer-databases`. For lost acknowledgments use `design-retries` before repeating an effect. Where a stale writer can outlive recovery, use `verify-protocol` and check actual commit authority.
3. In a disposable destination with harmless recipients, start each trial from the same known state. Capture acknowledgment independently. Inject one failure, restart through the supported path, read back the complete result through a fresh client and repeat recovery. Also test interruption during recovery, partial I/O and resource exhaustion where relevant. Preserve the cut, fault, seed and observed images. [SQLite's crash testing](https://www.sqlite.org/testing.html) illustrates how a storage simulator can exercise these cases.
4. Check that a torn update and loss after acknowledgment are detected. Permit a fully committed update whose acknowledgment was lost when the contract allows it. A successful open alone cannot establish either property.

## Check an old-or-new contract

Install this skill, `engineering-mode` and `compose-guarantees` side by side from the same release.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" verify-failure-atomicity
```

The [checker](scripts/check.py) accepts complete `old` or `new` snapshots before acknowledgment and requires `new` afterward. Its policy fixes both snapshots, an ordered list of unique `cuts` and `ack`, the first cut with a received acknowledgment. Snapshots map every expected object to its lowercase SHA-256 digest over a fixed encoding or to null for observed absence. An unreadable object is unknown and must hold the decision.

Facts supply `readbacks` keyed by exactly those cuts. Each entry has the observed boolean `acknowledged` and snapshots `first` and `reopen` from successive recoveries of the same trial without intervening writes. The second read must match the first. See `example()` for synthetic digests and a mixed-generation failure.

Report the actual cuts, independent readbacks, tested platform and unresolved failure classes. The checker relies on the observer to include every relevant object and failure point. Use a different predicate for a contract requiring an earlier durability boundary or additional permitted states.
