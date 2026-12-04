---
name: coordinate-workers
description: Coordinate multiple workers on separable engineering tasks with explicit ownership, shared interfaces, and combined acceptance evidence. Use for parallel implementation, choosing a sustainable worker count, or independent investigations that need one consolidated result.
---

# Coordinate parallel work

Identify what can proceed independently and what requires one shared decision first. Agree on the producer/consumer contract, fixture, or output format that workers will share. If the important decisions are tightly coupled, keep them with a single owner until the boundary is settled.

Give each worker a self-contained brief with its goal, starting revision or input identity, writable scope, interface commitments, acceptance check, and expected output. Isolate competing writes, including generated files and test state. Assign shared changes such as a schema or dependency lockfile to a named owner. A worker that discovers an incompatible assumption should communicate it before other workers build on it.

For implementation, designate one integrator. Collect each worker's change, check result, and tested revision. Match those to the accepted interface, integrate in dependency order, and run the agreed journey through the combined public surface. Record the integrated revision and configuration. If a worker drops out or the combined check cannot run, state which part remains open. For independent investigations, aggregate findings and account for missing coverage without requiring a software integration run.

For resumable jobs, persist the logical task, attempt, owner or lease generation, input revision, last confirmed step, destination operation key, and any accepted artifact. Keep this handoff outside the worker's disposable workspace. On takeover, read the authoritative destination before issuing another effect. Publish an accepted result only while the current grant still belongs to that attempt. In a fixture, stop one worker after external success but before acknowledgment, recover the original result, and then resume the stale worker. Check the recipient saw one effect and the newer accepted result survived. Use `design-retries` for unresolved external outcomes and `verify-protocol` for the ownership handoff.

When sizing a pool or when ready changes start to accumulate, use the [parallel capacity guide](references/parallel-capacity.md) to measure accepted work, bound admissions to the available verification capacity, and identify when to reduce concurrency.

For example, an API worker may return a renamed field while a UI worker's fixtures still use the old name. Both local suites can pass. Load the UI against the integrated API and confirm the expected value is visible to the user.

The handoff should make clear who owned integration, what was checked together, and which dependencies or slices remain unresolved.
