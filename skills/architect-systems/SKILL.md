---
name: architect-systems
description: Design or revise how work, state and resources are divided across a system. Use for new architectures, shared bottlenecks, failure isolation or an existing design outgrowing its assumptions. Use map-service-capacity for sizing a fixed layout.
---

# Choose where work runs, waits and commits

Identify the design decision and its owner. Which operations must keep working, for whom, within which deadlines and costs, and during which failures? Name the simplest design that might suffice. For an existing system, identify the revision and configuration. Find the assumption that has changed or is closest to breaking. Separate observed behavior, estimates and unknowns. Keep the analysis proportional to the decision.

## Choose the boundaries

Start from the caller's operation and the invariant it depends on. Keep decisions that must commit together under one authority unless there is a reason to distribute them. For each split, name what can now scale, fail, deploy or change independently, what still has to coordinate and which partial failure the new boundary introduces. A module, queue or resource limit may be enough.

Explain what actually upholds the promise today, even when recommending no change. Walk through one event that would break it if that mechanism disappeared. For example, if a single writer orders updates to each account, show how two independent workers could commit out of order and where a proposed split would preserve that ordering.

## Follow one useful outcome

- Trace a representative operation from arrival to the point where the caller can rely on the result. Locate the source of truth, who may mutate it, what an acknowledgment promises and what survives a restart. For writes, check the next consequential read. Who must see the change, by when, and what happens if a cache or replica lags? Follow a competing operation or background task through any shared resource. Cite code, configuration or traces when available.
- Mark the waits that determine latency, including the slowest required branch at a join. Separately count total work across branches, retries and copies. Include a control path such as scheduling, invalidation or checkpointing when its load grows with the system. Two queues can still share one constrained writer.
- For a new system, sketch the smallest concrete arrangement of compute, storage and communication. Make the operating assumptions explicit. For a change, show only the affected paths and what stays compatible.

## Find what breaks first and what breaks next

Choose the workload change most likely to reverse the decision, such as a hot tenant, longer inputs or a maintenance window. Preserve each class's required outcomes. Check both normal operation and a credible degraded condition.

- Estimate demand on each plausible limit in matching units. Sum arrival rate times work per arrival across classes. Check the busiest shard, link or serialized step as well as the fleet total. For memory include concurrent live data and copies. Use ranges when inputs are uncertain.
- Check how long urgent work can be blocked even at low average load. A 5 ms request behind a 150 ms nonpreemptible batch on one worker can miss a 50 ms deadline despite strict priority. Test smaller slices with priority checks between them, or isolation. Count switching costs and verify the batch still progresses.
- If arrivals outpace service, locate where work accumulates and who pays when the buffer fills. Estimate recovery from spare service while arrivals continue. With no spare capacity the backlog cannot drain at that load. A throughput bound alone cannot establish deadlines or tail behavior.
- Distinguish a slow stage from a queue waiting on something else. Give a competing explanation and the smallest observation that separates them when the cause is uncertain. Predict which constraint takes over after the proposed change. If the evidence cannot decide, say what to measure before committing.

## Make a choice that can be maintained

Compare the current or simplest design with the smallest credible change on the same useful work and budget. Consider eliminating work before adding machinery. Explain which dependency, queue, ownership rule or failure boundary changes. Account for new coordination, data movement and operator work. Reject a faster path that loses acknowledged work or starves a required class.

For overload or partial failure, say what is bounded, what waits or degrades, who still makes progress and how recovery finishes. Cover mixed versions, in-flight work, cutover and a safe fallback when changing durable state. Identify an irreversible step before proposing it. Keep existing authorization limits.

Return a recommendation, the decisive evidence or bound, the most important residual risk and the next test that could overturn the choice. Include a concrete signal for revisiting the design and who should respond. A short answer is sufficient for a narrow decision. For a larger change, include a compact before-and-after sketch and the first independently useful migration step.

Use the relevant specialist when work proceeds to a separate decision. Use `engineer-databases` when the design depends on a constraint, access path or replication guarantee inside the store. Use `measure-performance` to compare measured speed, resource use or cost, `map-service-capacity` to establish sustainable load or provisioning and `enforce-architecture` to make a chosen boundary executable. Keep modeled predictions distinct from verified results.
