# A builder's guide to delegating engineering work

Consider a search service whose interactive queries stall during index rebuilds. The builder owns the tradeoff between freshness and latency. Agents can gather the evidence, run experiments and carry out actions already within their authority. Start at the decision the project actually faces.

## Decide what to fund

Use `plan-delivery` to put two plausible requirements side by side. In one design a newly indexed item must appear immediately. In the other, a documented delay is acceptable. Find a query that returns different results and check existing product commitments. If neither answer has authority, ask for that specific decision and continue work common to both. Use `validate-workflow` to gather user evidence where available.

With `allocate-work`, compare the cost and value of an investigation, a scheduling fix and an index rewrite. Charge the engineer who must review each result. If a one-hour probe can rule out the rewrite, unused coding capacity is a sound outcome.

## Decide how much supervision a task needs

Use `qualify-agent-workflows` when the same class of work recurs. Hold the worker count fixed, freeze acceptance and test the workflow against a supervised baseline. Give workers public contract examples, keep an independent final check, and account for rejected and unattempted tasks. Include an allowed alternative and a case where the worker needs the builder. Change the tool, execution rights, grader or traffic population and the old evidence may cease to apply. Use the [trial accounting guide](../skills/qualify-agent-workflows/references/trial-accounting.md) to compare repeated attempts. If the task can be derived from one authoritative definition, `automate-change` may eliminate ongoing agent work.

## Make parallel experiments independent

Use `isolate-workspaces` when queues, stores or background consumers can cross worktree boundaries. Have two workers use the same record ID, reset one workspace, then inspect both stores and test recipients. Check what a delayed worker can still do after expiry. Reuse immutable dependencies where compatible, and respect the project's build and resource policy.

Use `partition-failures` if all workers see the same failing search trace. Substitute a known-good reader or writer while preserving contracts and comparable timing. A query-scheduling defect with its own reproducer can have one owner. A ranking defect that appears only with the new reader and writer stays together. The integrator retains the original end-to-end test.

For independent hypotheses, `compare-designs` gives each worker a comparable baseline, workload and budget. `measure-performance` confirms the winner against unseen inputs. If a worker disappears after publishing an artifact, `coordinate-workers`, `design-retries` and `verify-protocol` guide the replacement through reconciliation with the destination before retrying.

## Decide what can serve traffic

Use `map-service-capacity` to find the supported load for both interactive-only and mixed interactive/rebuild traffic. Include correctness, tail latency, resource ceilings and backlog drain time. Records that go stale or time out still count. Record achieved load before crediting the next point on a capacity curve.

Once the integrated revision and release artifact have passed their checks, use `evaluate-canary` on the actual exposed cohort. A healthy average can conceal stale responses for large accounts. A control that is also failing does not make a bad candidate acceptable. A recommendation to recover must account for whether the old reader can read what the candidate wrote.

Use `rehearse-recovery` to restore an isolated copy and verify records against an independent history of acknowledged requests. Exercise a read, a new write and subsequent background processing. Measure from loss of service to successful user operations. A healthy process with lost records is an incomplete recovery.

## Let only the right exceptions reach the builder

`founder-brief` and `record-decisions` group questions settled by an existing decision and surface genuine exceptions. During an incident, `diagnose-defect` can assign read-only investigations while one owner coordinates changes. `prevent-recurrence` can retire an obsolete route or turn the incident into an executable check after recovery is verified. Contacting users remains subject to existing communication authority.

After release, use `validate-workflow` and `monitor-assumptions` to ask whether people actually completed searches during rebuilds. Distinguish eligibility, exposure, adoption, completion and missing evidence. Return an unmet product objective to allocation. A successful release proves that the change shipped. Product value needs its own observation.

For practice, use the [seven public fleet exercises](../examples/fleet/README.md). Each has a concrete decision and a way to tell whether the workflow missed something important. Reserve fresh cases when qualifying your own workflow.
