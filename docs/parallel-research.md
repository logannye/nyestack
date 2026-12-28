# Run a research campaign in parallel

Start each sprint with one question and an explicit test for a satisfactory answer. **Run independent work as soon as its inputs are ready.** A proof can enter verification while another approach is still searching. A slow search should hold up only the work that depends on it.

The [research handoff](../ROADMAP.md#one-research-handoff) defines what to preserve. Use [coordinate-workers](../skills/coordinate-workers/SKILL.md) for assignments and [run-experiment-campaigns](../skills/run-experiment-campaigns/SKILL.md) for budgets, retries and shared feedback. Process concurrency grants no permission to delegate, disclose private records, use a remote host or release a result.

## Before dispatch

1. Pin the question, answer type, assumptions, source revisions, checker, expected result and stopping rule. Consult the permitted Atlas before selecting a strategy. Freeze the reference snapshot and record which candidates each route may see.
2. Start a [private controller session](../skills/engineering-mode/references/route-sessions.md). Give each task an identity, inputs, prerequisites, writable scope, guide or project check, resource share, timeout, output and acceptance test. Keep joint premises together and alternative proofs separate. Record which alternatives share a provider.
3. Check access, names, paths and available space. Budget the whole job across clients, child processes, native threads, memory and disk. Leave capacity for checking and recovery. Use the stricter of the project limit and the actual grant. A scheduler that leases slots per job must be able to acquire them. Reserving the same slots in a parent can block every child.
4. Qualify one complete path on a frozen input. Reproduce the probe under concurrency and compare identities, outputs and expected refusals with an independent reference. Keep timing separate. If equivalence fails, preserve both attempts, isolate the affected work and requalify before scaling it.

## Schedule by actual prerequisites

Use the approved local collector for independent checks and its dependency scheduler for a graph of jobs, where available. Share immutable providers. Give every attempt fresh private scratch. Refill free slots from the ready queue, prioritizing work that unlocks the longest chain of downstream checks. Reduce intake if unchecked results accumulate.

| As soon as this is available | What can run together | What still has to wait |
| --- | --- | --- |
| Authorized inputs and scope | Independent Atlas queries for methods, results, counterexamples and missing premises | Choosing definitions and a proof strategy requires reviewing the relevant sources. |
| Fixed target and reviewed sources | A direct proof, structural search, boundary examples and checks of existing providers | A new bridge needs the exact source and target. Keep comparison routes isolated where required. |
| One complete candidate | Replay, dependency audit, counterexample tests and checks of unrelated candidates | Each receiving use requires its checked correspondence, every premise of its selected route and current permission. |
| Verified premises | Independent receiving applications, alternative proofs and rejection controls | The owner reconciles the complete planned set before accepting the combined result. |
| Committed private record | Independent lookups, checks of cited bytes and searches for newly enabled questions | Reporting closure depends on readback under the committed version. |

For example, two routes to the same answer require **A and B** or **C and D**. If A and B pass, start checking their application while D is pending. A failure of A reopens its uses. C and D can support a separate application only after their own checks. If both routes depend on a withdrawn definition, revisit both. Reconstruct the same outcomes from the retained evidence after restart.

## Finish and learn

- Serialize only the part that requires it. Examples include qualification, an unready dependency, an exclusive write, a safety or permission check and an exhausted resource budget. Give each decision one owner. Keep unrelated work moving within the remaining grant.
- Reconcile planned identities in plan order regardless of completion order. Account for omissions, conflicts, duplicate replies, failures and cancellations. Recover uncertain attempts by [original intent](../skills/engineering-mode/references/frontier.md#reconcile-and-resume). Recheck changed support and run the combined gate. Never promote a search hit or a worker receipt to a theorem.
- Report the first independently checked result promptly. Complete the remaining scope, register permitted outcomes including negatives, and read back the records. Follow the [charter](discovery-charter.md) when deciding what the evidence establishes.
- Record the worker limit, peak active jobs, elapsed time to the first checked result and to closure, retries, and reasons for waits. Distinguish queueing, computation and final integration. Use [measure-performance](../skills/measure-performance/SKILL.md) for comparisons. A faster verification step alone cannot establish faster discovery.

For authorized multi-host searches, use the [frontier protocol](../skills/engineering-mode/references/frontier.md#prepare-a-real-handoff). Check host grants, budgets, recovery and isolation separately. A local run establishes only local behavior. Phase 6 stays on hold.
