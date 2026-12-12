---
name: verify-memory-safety
description: Establish safe ownership, aliasing, bounds and reclamation when native buffers, unsafe operations, foreign calls or asynchronous callbacks change. Use for object lifetimes and access validity. Use measure-performance for memory cost alone.
---

# Verify a buffer across its whole lifetime

Choose the allocation whose invalid access would matter. Give it an identity that survives callbacks and distinguishes reuse of the same address. Trace one real caller through creation, publication, every borrower, cancellation, final access and reclamation. Include errors and shutdown.

## Establish each precondition

1. At each unsafe access, record the object, permitted range, initialization, alignment, access mode and lifetime argument. Derive size and offset in the target arithmetic. Check conversions, strides and multiplication before constructing a view. A valid allocation can still contain uninitialized bytes.
2. Prefer one owner, a checked view and an explicit lifetime. When memory crosses a foreign interface, match the actual target layout, type widths, allocator and deallocator, threading, unwinding and generated bindings. Check who can retain a pointer after return. Isolate remaining unsafe assumptions in a small wrapper. See the [Rustonomicon on asynchronous callbacks](https://doc.rust-lang.org/nomicon/ffi.html#asynchronous-callbacks).
3. Mark when new borrows stop and how existing users finish. Cancellation can return to the caller while a callback is still running. Require a join, an ownership transfer or another justified reclamation protocol. For concurrent publication use `verify-atomics`. Use `compose-guarantees` when separate owners supply the lifetime or peak allocation promise.

## Exercise the disputed lifetime

Use a disposable fixture with observable ownership events. Delay a borrower across cancellation. A simulated early release must fail while retaining storage through the last access and freeing exactly once must pass. Exercise the actual adapter safely with independent observation, including boundary sizes, errors and address reuse. Run appropriate native checks in the project's authorized environment. For Rust, consider [Miri](https://github.com/rust-lang/miri) for supported executions or [Kani](https://model-checking.github.io/kani/) for a scoped harness. Record tool bounds, unsupported foreign code and unchecked schedules. Keep Rust builds and executable tests on authorized hosted runners unless local builds are explicitly approved.

## Replay one observation

Install this skill, `engineering-mode` and `compose-guarantees` side by side from the same release. Run this isolated example.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" verify-memory-safety
```

The [checker](scripts/check.py) covers one allocation with a single initialized prefix and read-only borrows. Pin `buffer` (allocation generation), `owner`, distinct `readers` (one ID per borrow), `width` (power-of-two bytes) and `mode` (`cancel` or `complete`) in policy. Supply the same `buffer` and ordered `events` in facts. See `example()` for full inputs.

Begin with `["allocate", owner, bytes, alignment]` and `["initialize", owner, prefixBytes]`. Each reader must `borrow`, perform one or more `["read", reader, byteOffset, byteCount]` operations and `return`. Other events are pairs of operation and actor. In cancel mode the owner must `cancel` with a borrow outstanding, prevent new borrows and exercise a delayed read. Finish with the owner's sole `free`.

Report peak borrows, reads, the observer's coverage and the release path. This replay assumes a faithful event order. It leaves access provenance, hidden writers, ABI correctness and unobserved lifetimes open.
