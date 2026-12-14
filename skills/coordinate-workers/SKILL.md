---
name: coordinate-workers
description: Use when dispatching or integrating parallel workers, consolidating independent investigations, or sizing a worker pool. Assign each worker its skills, scope, output and acceptance test and reconcile the combined evidence.
---

# Coordinate parallel work

Identify what can proceed independently and what requires one shared decision first. Agree on the producer/consumer contract, fixture, or output format that workers will share. If the important decisions are tightly coupled, keep them with a single owner until the boundary is settled.

State which uncertainty a second worker can resolve. Skip extra reviewers when a deterministic check settles the question. Reserve time and capacity to verify the combined result before adding writers.

For a shared budget, reserve confirmation and integration costs first. Give each worker a share and stop condition in its brief, or have one owner admit work against the remaining balance. Count retries and delegated work. Check that spending, outstanding commitments and reserves fit the total. Reassign unused capacity only when the previous attempt can no longer spend it.

| Purpose | Assignment | Integration owner's check |
|---|---|---|
| Coverage | Divide an explicit inventory into distinct slices. | Reconcile returned items against the inventory. Mark missing slices open. |
| Design search | Give independent builders the same brief and incumbent. | Use `compare-designs`. Name the baseline in each brief. Keep final cases and scores with an independent reviewer until selection. Retest any combination. |
| Falsification | Give reviewers different ways the promise could fail. | Use `challenge-change` to replay contrary evidence and retain consequential unknowns. |

Ask for a short return with the revision, exact check, result, contrary evidence, gaps and links to retained artifacts. Leave large traces in the authorized evidence store.

Give each worker a self-contained brief with its goal, starting revision or input identity, writable scope, interface commitments, applicable skills and the conditions that activate them, expected output, and acceptance check. When no specialist applies to its subtask, name the normal project check. The worker must open each applicable guide in its own context and apply it. If a new failure, shared resource or risk appears, revisit the route before proceeding with the affected work. Isolate competing writes, including generated files and test state. Assign shared changes such as a schema or dependency lockfile to a named owner. A worker that discovers an incompatible assumption should communicate it before other workers build on it.

For implementation, designate one integrator. Collect each change and the worker's evidence for its assigned obligations. A worker's statement that it used the named skill cannot establish acceptance. Match the results to the accepted interface, integrate in dependency order, and run the agreed journey through the combined public surface. Record the integrated revision and configuration. If a worker drops out or the combined check cannot run, state which part remains open. For independent investigations, aggregate findings and account for missing coverage without requiring a software integration run.

When several owners supply one promise, use `compose-guarantees` before dispatch. Assign the assumptions, permitted effects and local check to each worker. Keep an independent check for the combined outcome with the integrator.

For resumable jobs, persist the logical task, attempt, owner or lease generation, input revision, last confirmed step, destination operation key, and any accepted artifact. Keep this handoff outside the worker's disposable workspace. On takeover, read the authoritative destination before issuing another effect. Publish an accepted result only while the current grant still belongs to that attempt. In a fixture, stop one worker after external success but before acknowledgment, recover the original result, and then resume the stale worker. Check the recipient saw one effect and the newer accepted result survived. Use `design-retries` for unresolved external outcomes and `verify-protocol` for the ownership handoff.

When sizing a pool or when ready changes start to accumulate, use the [parallel capacity guide](references/parallel-capacity.md) to measure accepted work, bound admissions to the available verification capacity, and identify when to reduce concurrency.

For example, settle a shared field rename with `design-interface` before splitting API and UI work. Both local suites can pass against incompatible fixtures. Load the UI against the integrated API and confirm the expected value is visible. Include any supported older clients in the check.

Return the integrator's name, the combined revision and checks when relevant, and unresolved dependencies or slices. Keep an affected acceptance claim open when a required guide or check was unavailable.

For a parallel mathematical search use `verify-exhaustive-search` to check the partition against the original domain. A full set of receipts can still omit a case.
