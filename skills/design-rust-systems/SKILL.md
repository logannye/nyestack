---
name: design-rust-systems
description: Decide where Rust earns its place in a system, then design, implement, or review that component against production constraints. Use for low-level services, native libraries, data processing, or workloads with tight CPU, memory, latency, or platform requirements.
---

# Design production systems in Rust

Start with the caller, the deployment target, the failure that would matter, and the resource budget. Honor the requested stage. An architecture review should leave the builder with a language decision, an interface, and a way to test the decision. An implementation should deliver a working slice through the real caller.

## Decide where Rust earns its place

- For an existing system, profile the critical path under a representative workload. Separate CPU, queueing, allocation, I/O, and downstream waits. Estimate how much of the end-to-end budget a replacement could recover. Compare the simplest credible improvement in the existing stack with a Rust component. Include crossing the boundary, packaging for supported targets, operating it, and keeping two implementations compatible.
- For a new system, start with hard constraints such as a required native ABI, bounded memory on a device, predictable allocation, or CPU cost per completed operation. Identify the smallest prototype that could disprove the choice. State which assumptions await measurements. An established Rust workspace or a native-library requirement can justify Rust without a performance contest.
- Choose a concrete boundary. This can be a new Rust service, a library behind the existing API, or keeping the current language. Keep an existing implementation as a comparison or rollback path where practical. If the limiting factor is a database round trip, address that dependency before claiming a faster implementation language can meet the latency target.

Write the best possible caller time beside a proposed speedup. If parsing costs 20 ms of a 50 ms serial request and the new boundary adds 4 ms of required copies, even free parsing leaves 34 ms. A 30 ms target requires another change. Check that copies fit the peak live byte budget while both runtimes hold the data. Use `measure-performance` to test the complete boundary on the intended build.

## Design the component a caller can rely on

1. **Write the observable contract.** Define accepted inputs and limits, outputs and errors, ordering, partial effects, cancellation, and recovery where relevant. Make invalid states difficult to construct. Validate external lengths and arithmetic before allocating or indexing. Plan who owns each buffer or resource, who can mutate it, and when it is released.
2. **Make resource bounds explicit.** Count peak live bytes across input, output, queues, active workers and temporary copies. A queue with a fixed number of slots can still hold unbounded bytes. Limit work before expansion and define what a caller sees at capacity. Choose synchronous or asynchronous execution from the waiting and CPU profile. Bound CPU work, avoid blocking an async executor, and define what happens to admitted work during shutdown.
3. **Choose a simple safe implementation first.** Sketch the hot path and its data layout. Look for repeated scans, per-record allocations, copies at a language boundary, or lock contention before considering SIMD, atomics, or custom allocation. Borrow data when its lifetime is clear. Take ownership when the caller may reuse or free it. Use profiling to decide whether additional complexity pays for itself.
4. **Contain unsafe and foreign code.** If required, isolate it behind the smallest defensible API. State the safety conditions and identify where each is established. Check pointer validity, alignment, aliasing, ownership and deallocation, thread affinity, and ABI/unwinding behavior as applicable. Record the caller's obligations if a safe wrapper cannot establish them. Document the reasoning alongside the code. A memory-safe interface still needs evidence for business logic, deadlines, and progress. See the [Rustonomicon on foreign interfaces](https://doc.rust-lang.org/nomicon/ffi.html).

## Decide whether it can ship

- Compare outputs, errors, and side effects with an independent oracle or the existing implementation. Exercise the public adapter, boundary-sized inputs, malformed inputs, and the relevant overload or recovery paths. Use targeted tools where they address a named risk. A test, a bounded exploration, and a proof support different claims.
- Measure the deployed path using its intended release profile, features, target architecture, allocator and realistic input mix. Compare correctly completed work at the same offered load. Report tails, throughput, CPU, peak memory, errors and rejections as relevant. For a native extension, include marshaling, copies, packaging and calls from the host runtime. A kernel microbenchmark can guide tuning but cannot establish a service-level gain.
- Follow the user's and project's build rules. Under Nye's Rust storage policy, keep non-build work local and batch native compilation, executable tests, benchmarks, and packaging on hosted CI or an already-authorized remote machine. Local compilation requires explicit opt-in, including implicit builds through package tooling. If validation is unavailable, hand off the exact remaining checks. A previous binary cannot validate changed source.

For example, an ingestion worker can bound memory by admitting batches against a byte budget that covers decoded output as well as input. If the producer retains its input until acknowledgment, account for its lifetime and any additional copies. Exercise a small input with the largest permitted expansion. Admit it when capacity is available, and verify the documented rejection or backpressure when capacity is exhausted. Check that cancellation releases the reservation once the work has actually stopped using the memory.

Return the language decision and why, interface and resource budget, measured results or planned checks, and the criterion for keeping, revising, or rolling back the change. For completed checks, give the source revision, platform, build features and evidence. Name unresolved gates before making a production claim.

For unsafe or foreign operations use `verify-memory-safety` to account for every borrower and the last permitted use. Use `verify-atomics` for memory ordering and `optimize-kernels` when the bottleneck is a specific computation.
