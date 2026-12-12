---
name: verify-protocol
description: Verify safety and progress in a multi-step protocol under interleaving, message loss, retries, crashes, or recovery. Use for worker leases, coordination protocols, queues, and mixed-version participants.
---

# Verify a protocol under failure

Choose a caller-visible forbidden outcome and, if callers depend on eventual completion, state that obligation separately. Name the participants, persistent and volatile state, observable outputs, and failure model. Specify the initial states, including recovery from an in-flight operation.

## Model the events that matter

1. Map each transition to an implementation site and its actual atomic boundary. Split a database commit from an acknowledgment, a read from a later conditional write, and a timeout from revocation unless the implementation really makes them indivisible. Include competing workers, delayed or duplicate messages, and old/new participant behavior where supported.
2. Express safety as an invariant over reachable states or a restriction on observable histories. State progress with explicit assumptions about scheduling, delivery, recovery and resource availability. Give a reachable successful trace as well as a contested or failing trace. Check that the assumptions permit the hazards under study.
3. Run a suitable model checker or proof tool. For exhaustive exploration, record the bounds on participants, messages, versions and failures, reductions, and whether the search completed. For a proof, identify the invariant or progress argument, theorem and trusted assumptions. Keep a replayable trace for a violation and classify whether it is feasible in the implementation.

For an explicit-state TLA+ check, use the [TLC workflow and runnable lease example](references/tlc-protocol.md). It includes the finite configuration and a failing control. Pin the specification, TLC configuration, tool version, invariants and any fairness assumptions. Verify that the selected run reached useful states and checked the named property. Treat disabled invariants, exhausted search budgets and unexpected changes to model bounds as unresolved until explained. For a claim about shipped behavior, run the contested sequence through the real adapter with independent observation of the committed effect, or supply a checked refinement that links those operations. A model result can still stand on its own within the declared abstraction.

When the legal ordering is in dispute, extract a short witness from the checker output. Keep the raw trace. For each step show the actor, transition, observed value, corresponding adapter operation and the first violated rule. Mark hypothetical steps and gaps in that mapping. Use a table for one schedule and a diagram only when branches change the decision. Claim a shortest trace only when established by the search.

For a worker lease, require that a stale holder cannot commit after a newer lease is granted. Model A pausing, B acquiring a newer token, and A resuming before B writes. Removing the token check on an isolated model should admit A's stale commit. Replay that schedule through the actual storage adapter where possible. The protection depends on validating against the current grant and committing atomically. Checking only the token of the last completed write can let this particular schedule through.

For interrupted jobs, also place the external commit, receipt persistence and acknowledgment in separate transitions. Let the original actor return after its successor reconciles the receipt. Check that the external operation occurs once within the stated deduplication contract and that the stale actor cannot replace the accepted artifact. Model an unavailable receipt lookup as an unresolved state. Replay through a test recipient and the actual commit boundary when claiming coverage of those adapters.

Hand off the properties, assumption list, model and source revisions, command, result and uncovered schedules. Describe how implementation correspondence was proved, exercised, or reviewed. Keep model and implementation outcomes separate. A passing source-level replay covers the schedule it ran. A progress claim remains conditional on its stated fairness and recovery assumptions.

If a modeled step depends on atomic visibility, use `verify-atomics` to justify that step in the language memory model. For a durability boundary use `verify-failure-atomicity` to check interrupted writes and recovery.
