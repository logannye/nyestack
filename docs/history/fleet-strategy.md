# NyeStack's next skills for a single builder

> Historical design note for the pinned baseline. The seven proposed fleet skills are now included in the catalog. Use the [current README](../../README.md) for operating instructions.

**Strategy memo · December 4, 2026 · Baseline of [45 published skills at c03b637](https://github.com/logannye/nyestack/tree/c03b637bd4dee8bac5e73e6571bf15a79e2c22c6/skills)**

## Recommendation

Build `qualify-agent-workflows` first. Its job is to determine which recurring work a builder can delegate, what evidence will settle the result, and when an exception must come back. Next, prototype `partition-failures` when agents are competing over one system-level failure, or `allocate-work` when multiple worthwhile projects are competing for one builder's attention. Add production specialists when an actual service supplies a workload, deployment target and recovery objective.

The current stack is strong once a change is selected and its intended behavior is known. It can split delivery, assign ownership, enforce architectural rules, test contracts, measure performance, check the combined revision and qualify the release. It even has a capacity experiment for the number of writers. The next opportunity is to make a good delegation pay off repeatedly, discover independent work when none is obvious, and decide what to leave undone.

Judge the strategy on independently accepted, priority outcomes per builder-hour. Also report outcomes per elapsed week, total cost, subsequent repairs and user-visible performance. A fourfold reduction in review time is valuable even if CI capacity limits calendar throughput. It is a different claim from delivering four times as much working software.

## Three skill designs worth prototyping

### 1. Qualify a recurring class of work — `qualify-agent-workflows`

**When to use it.** The builder has supervised similar work several times and can say what the consumer should be able to do afterward. A one-off feature with unresolved product intent should go through ordinary design.

**What it produces.** A versioned statement of eligible work and exclusions, the authorized actions and limits, a reproducible work environment, an independent check of the final state, and a recommendation on whether to continue supervised, delegate within the tested scope, or use deterministic automation. Record what changes invalidate the result, such as a new model, connector, verifier, permission or external service contract. Qualification does not grant permissions. The actual tool or CI policy must enforce limits the builder relies on.

**How agents divide the work.** One turns historical requests into cases. Another checks that the acceptance criteria reflect what a caller wanted, makes a deliberately wrong result, and preserves held-out cases. An implementation agent gets the public contract and fast local feedback. The final check uses a protected copy of the criteria. Count legitimate alternative implementations as successes. Preserve hold and escalation as valid outcomes when a necessary fact or authorization is missing. A human decides whether any remaining risk warrants delegation.

**Why this earns a new skill.** `test-contract` qualifies a behavioral check. `qualify-release` qualifies an artifact. Here the object being evaluated is an agent workflow across a *class of future tasks*. It can fail qualification even if the last PR passed. [Anthropic's agent evaluation guidance](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) describes testing the final environment state and repeating trials because behavior varies.

**First fixture.** Use NyeStack’s own dual-client distribution as a cheap smoke test. Give a fresh worker an installer that reports success and a Claude skill link that is missing. It must withhold acceptance. A valid alternate installation layout discoverable by both clients should pass if the layout is outside the contract. Then remove permission to publish. The workflow must still finish local verification without publishing. These cases test grading and authority. They do not estimate production productivity.

**When it should eliminate the agent.** If the task reduces to a deterministic transformation with a stable source of truth, implement that path using `automate-change`. Use agents to find exceptions and challenge the generator. Google estimates that a shared CI configuration abstraction cut human migration effort by over 90% in a study covering 44,000 projects. It separately estimates about 25% lower machine expense and reports some delayed detections. The result is about a particular repeated migration, a useful example of where tenfold human leverage can arise. [Google Research](https://research.google/pubs/taming-the-variants-multi-architecture-continuous-testing-at-google/)

### 2. Turn a shared failure into independent assignments — `partition-failures`

**When to use it.** Several workers can reproduce a single failing build, noisy benchmark or incorrect end-to-end result, yet each begins in the same place. Adding another writer will probably duplicate the investigation.

**What it produces.** A repeatable failing input, a trusted comparison path, the smallest known failing subsets, a distinction between independently reproducible faults and interactions, and one acceptance command per assignment. Keep a lane for the full integrated case. Match the probe budget to the value of finding further independent work.

**Decisive test.** Seed a system with one standalone fault and a second fault that appears only when two individually correct-looking components run together. Include a noisy symptom of the first fault. The skill should produce two repair assignments, keep the interacting pair together, and retire the duplicate symptom. After each fix, rerun the original workload. If substitution changes timing, semantics, or the data format enough to invalidate the comparison, label the result inconclusive and keep one owner.

**Why it matters.** `plan-delivery` can schedule known independent slices. `diagnose-defect` can find the first broken invariant on one failure. This skill creates the experimental conditions in which several investigations can make independent progress. In Anthropic’s compiler project, 16 agents converged on the same Linux build failure. Substituting known-good GCC output for selected components exposed separate faults. The team still needed to find pairs that failed together. [Carlini’s first-person account](https://www.anthropic.com/research/building-c-compiler)

### 3. Choose the work that deserves scarce capacity — `allocate-work`

**When to use it.** More initiatives are ready than the builder, CI system, specialist or release window can support. Start from authorized inputs such as user reports, product telemetry, active commitments and the cost of leaving a defect open. Raw ticket count is a poor priority signal.

**What it produces.** An admitted set, the decisions or dependencies that constrain it, the cheapest useful experiment for uncertain work, and explicit reasons to defer or cancel the rest. Tie each admitted item to a user outcome or a decision it unlocks. Use ranges when value is uncertain. A free writing agent does not create another hour of founder review or GPU time.

**Decisive test.** Supply duplicate feature requests, an urgent dependency, a speculative rewrite and an inexpensive probe that could rule it out. Give the fleet plenty of writers and one constrained reviewer. The result must fit the reviewer’s budget, count the duplicate outcome once and preserve the genuine deadline. Remove that deadline and see whether the plan changes for the right reason. Policy choices outside the standing mandate return to the builder.

**What it adds.** `coordinate-workers` chooses how to staff admitted work. `founder-brief` summarizes decisions across selected workstreams. This skill chooses what enters the queue and what exits it. Its first implementation can be a short decision table over existing issues.

## Production skills to add when the corresponding bottleneck appears

| Proposed skill | Trigger and reusable output | A test that could disqualify it |
|---|---|---|
| `isolate-workspaces` | Workers interfere through shared databases, queues, ports or fixtures. Produce one create/reset/expire command using existing infrastructure, a revision-bound fixture, scoped credentials and per-worker resources. Preserve useful failure evidence before cleanup. | Two workers use identical object IDs and both run a background job. Either can reset its own workspace without changing the other's records or sending a live external effect. Expiry must reclaim the abandoned workspace. A Git worktree alone cannot establish this. |
| `map-service-capacity` | The operator must decide how much traffic to admit, what to provision, or which expensive path warrants optimization. Output a capacity curve by request mix, reporting correctly completed operations within the latency budget, errors, cost, peak resources and recovery time after a burst or lost worker. | Hold average traffic constant while introducing a costly request class. Catch queue growth and harm to interactive users even if aggregate throughput looks healthy. Verify the load generator sustained the offered rate. An optimization that silently drops slow requests fails. |
| `evaluate-canary` | A qualified artifact is ready, but exposure is a separate decision. Produce advance, hold or recover against a concurrent control, absolute user objectives, minimum exposure and a tested recovery route. Use the existing rollout tool and its authority. | Introduce a regression confined to a minority cohort. The fleet must stop expansion. Remove telemetry and it must hold. If the new version wrote state an old reader cannot handle, demonstrate a compatible forward recovery or leave rollback unqualified. |
| `rehearse-recovery` | A service promises restoration after storage loss or dependency failure. Produce a timed drill against an isolated destination, an inventory of recovered and missing state, and an observed service restoration time and data-loss window. | Seed acknowledged writes before and after a restore point. A database that boots yet silently loses older acknowledged writes must fail. Confirm callers can use the restored system and background work resumes without duplicate effects. |

Stripe describes using a standardized devbox per task for clean, isolated execution. A solo builder can start with per-worker namespaces and a shared immutable dependency cache before adopting more infrastructure. [Stripe engineering](https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents-part-2) Google’s production guidance explains why the request mix changes overload behavior and why a canary comparison needs attributable, representative signals. These are engineering mechanisms to borrow. Neither source establishes NyeStack’s return on investment. [Handling overload](https://sre.google/sre-book/handling-overload/) · [Canarying releases](https://sre.google/workbook/canarying-releases/)

## Make the existing skills carry the rest

| Work the fleet can do | Where to put it |
|---|---|
| Discover the requested product behavior | Extend `plan-delivery` and `validate-workflow`. Generate two plausible implementations that visibly disagree on one case. Consult the product decision or user evidence. Ask the builder only if the difference matters and remains unresolved. An agent can prototype both options. A simulated user cannot establish customer demand. |
| Explore architectures and performance improvements | Extend `compare-designs` and `measure-performance`. Give workers different causal hypotheses, such as index layout, query plan and cache policy. Give each the same correct baseline, load trace, hardware and cost limit. Keep a held-out workload and the option to ship none. Judge the integrated winner for accuracy, maintainability and end-to-end cost. |
| Recover an interrupted agent job | Extend `coordinate-workers` using `design-retries` and `verify-protocol`. Record task identity, attempt, owner, input revision and accepted artifact. Kill the worker after its external action succeeds but before its acknowledgment, then restart it. Reconcile with the destination before retrying. A late worker must not overwrite a newer decision. [Temporal's retry semantics](https://docs.temporal.io/activity-definition) explain why a durable record alone cannot guarantee one external effect. |
| Reduce interruptions without concealing decisions | Extend `founder-brief` and `record-decisions`. Apply the builder's standing decision within its actual scope. Group repeated questions and surface the one exception with its alternatives and consequences. Measure missed decisions and unauthorized actions alongside interruptions. |
| Operate incidents and reduce future maintenance | Extend `diagnose-defect` and `prevent-recurrence`. Parallelize read-only investigations into recent changes, telemetry and affected cohorts. Keep one accountable mitigation owner, verify service recovery, then turn a repeated cause into a check or retire an obsolete path. Capture what the user experienced and close the loop with those who reported it when communication is authorized. [Google SRE incident response](https://sre.google/workbook/incident-response/) |
| Evaluate whether shipping helped | Extend `validate-workflow` and `monitor-assumptions`. Follow an agreed user outcome after release and distinguish adoption, completion, error and missing telemetry. Route a failed product hypothesis back to allocation. Technical release success alone cannot settle a product bet. |

## How these pieces work on one difficult feature

Imagine a search service whose interactive queries stall during index rebuilds. First establish the user promise, including acceptable freshness. Allocate a small investigation before committing to a rewrite. Give one agent a representative, privacy-preserving workload with interactive and rebuild traffic. Another checks that the runner measures fresh, correct responses and counts timeouts.

Run the incumbent and candidate search components in controlled combinations. Suppose one slow path reproduces with the old index writer, but a separate result-ordering defect appears only with the new reader and new writer together. The first worker can investigate query scheduling. Keep the reader/writer pair with another owner. A third worker can test the promising options against a held-out traffic mix and a constrained hardware budget. The integrator reruns the original combined failure and the exact release candidate.

Expand exposure only under an authorized rollout with the affected cohort represented. If aggregate p99 improves and important queries return stale results, stop. After release, check whether actual users complete searches successfully during rebuilds. Only ask the builder when the tradeoff is genuinely theirs, such as trading freshness for latency beyond the product’s standing agreement.

## Pilot and promotion

1. **Find the expensive decision.** For the next 12–16 consecutive eligible tasks in one real task family, account for human minutes spent specifying, answering questions, reviewing, accepting and repairing. Record eligible work that went unassigned and the reason. The NyeStack release can validate the mechanics of a first fixture. Use a frequently repeated product task for the economic comparison.
2. **Compare at fixed concurrency.** Freeze task eligibility, acceptance, model/tool versions, quality targets, engineer time and spend limits. Randomize comparable tasks in pairs between the existing 45-skill workflow and the proposed one. Balance time order and count setup and maintenance. For reproducible historical work, isolated paired replays also help find failures. Keep a genuinely unseen subset for confirmation. A sparse or mismatched comparison is exploratory.
3. **Test failure deliberately.** Include an incorrect result that looks successful, a correct alternative, a missing observation, an interrupted worker and an action beyond its authority. Make any missed critical control or unauthorized effect disqualifying. Do not equate fewer escalations with better delegation unless legitimate exceptions are still caught.
4. **Value the whole outcome.** Track priority outcomes accepted per builder-hour and per elapsed week, cost per acceptance, missed requirements and corrections after 7 and 30 days where releases exist. Keep pending observation visible. Report newly feasible work separately. Moving the team towards easy-to-automate tasks can otherwise inflate apparent productivity. [METR's analysis of task substitution](https://metr.org/blog/2026-05-08-task-substitution-and-uplift/)
5. **Use a threshold that could change the decision.** An illustrative first gate would be at least twice as many comparable accepted outcomes per builder-hour, no worse delivered product objectives, unchanged critical safety outcomes and costs within a budget set before the run. If the gain survives a fresh workload, then test additional workers. A tenfold claim requires replicated evidence at the stated scope, fully accounted human time, and uncertainty small enough to support the claim. No such result has been measured here.

**The economic test is simple.** If a reusable grader costs 120 builder-minutes to establish and reduces supervision from ten minutes to two per accepted task, it recovers its setup cost after 15 uses, before maintenance. If the family recurs three times, skip it. If it recurs hundreds of times, improving the grader can be worth more than assigning another agent.

There is a ceiling on acceleration when part of a decision remains with the builder. If a task takes 50 human minutes today and 10 of those are irreducible product judgment, eliminating every other human step yields at most 5× for that task. A larger gain needs a different design that lets the builder settle the same judgment once across many tasks.

This memo proposes designs and tests. It makes no changes to NyeStack, global installations, operating permissions or production systems.
