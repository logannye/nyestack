---
name: verify-atomics
description: Check shared-memory publication, atomic orderings, fences and lock-free reclamation under a language memory model. Use verify-protocol for message protocols or storage transitions and verify-memory-safety for the lifetime of the object itself.
---

# Verify a shared-memory handoff

Name the forbidden observation, the language memory model and the build that executes the handoff. A passing stress run can miss a legal execution. First consider a lock or immutable handoff if it satisfies the actual progress and performance requirements.

1. List each load, store, read-modify-write and fence with the object generation, thread, source site and ordering. Include initialization, failure order on compare-exchange and destruction. Specify which write each consequential read may observe. A reused flag value can refer to another publication.
2. Connect operations sequenced within a thread to synchronization across threads. Show why every permitted source of the observed signal establishes the required happens-before relation for the payload. Check for races on non-atomic data. For C++ see [atomic ordering](https://eel.is/c++draft/atomics.order) and [write-read coherence](https://eel.is/c++draft/intro.races). For Rust check [the applicable memory model](https://doc.rust-lang.org/nomicon/atomics.html).
3. With `verify-protocol`, check the abstract operation's linearization point and progress assumptions separately. Suspend a participant, race two claimants and reuse a slot. Account for generation wraparound and a stale reference that appears current after reuse. Use `verify-memory-safety` to establish when reclamation is legal.
4. Explore the disputed case with a suitable memory-model tool on an authorized runner. Record threads, loop bounds, supported operations, reductions and search completion. Require a weakened control to expose the forbidden outcome in the model and a valid synchronization scheme to exclude it. Compare the modeled accesses to the actual implementation. Hold a universal claim when tool coverage or correspondence is missing.

## Check a single publication

Install this skill, `engineering-mode` and `compose-guarantees` side by side from the same release.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" verify-atomics
```

This [checker](scripts/check.py) exercises a sufficient ordering argument for one writer, no reuse, two atomic objects initially zero and a publication observed by every reader. Policy names `writer`, distinct `readers`, `payload` and `flag`. Facts map each thread ID under `threads` to events in program order. See `example()` for an exact pair of traces.

The writer stores payload then flag. Each reader loads flag then payload. Use `[operation, object, order, value]` with `store` or `load`, relaxed payload operations and 1 for the new values. Only one store writes flag 1. A release store and an acquire load on that flag establish publication. Either may use `seq_cst`. Alternatively, enclose both pairs in `["lock", mutex]` and `["unlock", mutex]` on the same mutex. A relaxed flag without that guard leaves the argument open even if the recorded payload is 1.

Report the synchronization route per reader, unsupported paths and remaining progress obligations. This checker inspects the supplied events. It does not enumerate executions or model fences, multiple writers or slot recycling.
