# NyeStack guarantee enforcement for parallel agents

**Decision RFC • December 4, 2026**

See the [installed gate guide](../../skills/engineering-mode/references/verification-gate.md) for the implemented repository interface. The graph planner, distributed coordinator and capacity studies below are examples or proposals.

Reuse the existing verification specialists. Add actionable lint diagnostics to the current routing policy and extend the router and protected verifier so a repository can express a promise once, specify how to discover every supported way to affect it, and name what independently establishes it. Most workers should see a small set of guides and actionable checks. One human should be able to change the promised behavior without becoming the reviewer of every implementation.

Read the [runtime and formal verification recommendations](VERIFICATION.md) for the commands, oracles and lifecycle gates an adopting project should provide.

**Success condition.** Given the same trusted policy, integration candidate, configuration and independent observations, the decision is reproducible regardless of worker count, retry count, branch order of arrival, or whether a worker mentioned the risk. More parallel workers may improve throughput only while the product's correctness and verification budgets are satisfied. No guarantee is made for properties outside the declared scope.

## 1. Starting point and choice

The design baseline, [NyeStack at ecdcd95](https://github.com/logannye/nyestack/tree/ecdcd956e0d6af5bc4e2a3a575d525c7fa22e58c) has an additive skill router, shared Codex and Claude instructions, dispatch, optional controller delivery records, and a base-owned verifier of Git objects. The [version 1 policy](https://github.com/logannye/nyestack/blob/ecdcd956e0d6af5bc4e2a3a575d525c7fa22e58c/.nyestack/skill-policy.json) maps paths to required guides and a handful of checks for the skill distribution. Required statuses on main cover skill evidence, package CI and formal examples. CI currently exercises the candidate's test and formal definitions. No human approval was required for routine changes. A critical checker still needs an owner with authority independent of the implementation author.

Since that baseline, [PR #5](https://github.com/logannye/nyestack/pull/5) shipped actionable lint checks and updated the skill router, documentation and installation. The [public CLI replay](runtime/README.md) uses the released commit. That release does not implement the distributed gate designed here.

Adopt an **additional, repository-owned guarantee manifest** alongside the v1 policy. Start with a deterministic command and existing CI. Use independent workers and a durable scheduler only after a measured queue warrants them. An always-on central service would introduce a new availability dependency before it has demonstrated value. Natural-language classification remains useful for suggesting additional work. It has no authority to remove an obligation.

| Alternative | Where it works | Reason for this decision |
|---|---|---|
| Stronger prose and implicit routing alone | Explaining intent, selecting a specialist for unfamiliar semantics | The current launcher can miss a stale-writer task. A green answer cannot reveal that an untested write path was overlooked. |
| Run all suites and proofs on every change | Small products with cheap, complete checks; conservative fallback for an uncertain fast path | Does not discover a missing invariant or monitor. Large queues can make branch results obsolete and tie up scarce proof or benchmark workers. |
| Guarantees with executable discovery and scoped checks | A recurring risk with identifiable writers, consumers and independent evidence | Gives early feedback, catches interactions after composition, and confines expensive verification to affected obligations. Precision depends on discovery coverage; unsupported areas need an explicit fallback. |

## 2. Contract at each decision boundary

| Boundary | Inputs from outside the author | Required outcome |
|---|---|---|
| Dispatch | Trusted target policy and guides, assigned goal, planned scope, known properties and operator requirements | Deliver the union of applicable guides per assignment before affected work. Record guide digests in controlled fleets. No protected guide available means that part stays open. |
| Implementation | Public API, owned modules and writing capabilities, caller promises, existing project tools | Prefer a type, API or atomic write that prevents the mistake for every caller. Run fast compiler, lint, type and behavioral checks as applicable. Encode enforceable constraints in executable lints or tests. Report a stable rule ID, exact source span, observed violation, consequence, and concrete repair in the editor, local command and CI. Retain required directives, licenses and observable API documentation. Move lasting design rationale to a versioned decision record when a rule cannot check it. |
| Integration | Target identity, exact parents and combined tree, base policy, candidate inventory and independent check results | Recompute affected guarantees on the whole combined candidate. Every applicable merge obligation needs admissible evidence. Missing history, unclassified sensitive behavior or stale evidence holds that decision. |
| Release | Authorized release request, immutable artifact digest, trusted build provenance and consumer smoke result | Verify that the tested source and configuration produced the artifact about to be released. A merged change or a provider's successful job label alone cannot authorize publication. |
| Runtime | Actual deployment digest, cohort, observation window, trustworthy signal and response owner | Report healthy, breached or unknown according to a versioned predicate. For a safety-critical rollout, breach or inadequate observation holds expansion. Rollback or compensation uses the existing authority and a compatible recovery plan. |

An ordinary documentation edit can finish after the baseline. A proof of an algorithm cannot substitute for testing a database adapter. A passing pre-release test cannot supply an observation that exists only after deployment. “All done” always names the stage.

## 3. What one repository declares

Each guarantee records a stable ID, owner, externally observable property, authority domain, scope and explicitly unsupported surfaces. Version the manifest, extractor and checker registry together. The proposal does not allow candidate-defined commands to run with verifier credentials.

| Field | Required semantics |
|---|---|
| `discover` | Trusted extractor IDs, inputs, protected capability or API sink, entrypoint and direct-writer inventory, schema/permissions/config inputs. Record exactly which languages, dynamic loading and external writers are covered. |
| `requires` | Per stage, list additive skill IDs, registered check IDs, what counts as a pass, independent oracle, authorized evidence issuer and allowed input scope. Guide delivery is a separate obligation from behavior. |
| `invalidate` | Source and dependency closure, caller or writer inventory, model assumptions, compiler/checker/driver version, flags, storage semantics and environment. Unknown closure may not be reused across trees. |
| `respond` | Who acts on a violation, when to hold, time/freshness limit, healthy/violation/missing-signal controls, recovery scope, and procedure to revise a mistaken rule. |
| `cost` | Execution class, resource units, deadline, timeout, bounded retry budget, and whether a result can be shared. No policy may waive a required outcome merely to meet a latency target. |

The [executable lease policy](planner/policy.json) illustrates one property's selection fields. The remaining production fields above are design requirements. Reject duplicate/unknown IDs, unknown fields in a supported schema, dangling references, absence of an owner or independent oracle for a mandatory check, and cycles between check prerequisites. Unsupported schema versions yield an explicit hold. Validate references against the pinned skill catalog and verifier registry before the policy can become active.

**Choose the method from the failure.**

| Observed change | Required skills and evidence to encode in the consuming repo |
|---|---|
| A new caller or writer reaches protected state | `enforce-architecture`, `map-guarantees`, and an inventory check that detects both direct and indirect access. Legitimate read-only paths remain usable. |
| Ownership transfer, message ordering, or retry after an ambiguous remote effect | `design-concurrency`, `verify-protocol`, or `design-retries` according to the actual operation. Test interleavings and real adapter behavior; use TLA+/TLC for an explicitly bounded critical protocol when the policy calls for it. |
| A critical pure decision or optimized replacement promises mathematical equivalence | `verify-contracts`, `design-verified-core`, and/or `check-refinement`. A Lean proof may cover the specified kernel. Record assumptions, forbidden proof placeholders, and the path from the shipping caller to the checked implementation. |
| A workspace, UI, CLI, or API promises a durable effect | `test-contract`, `verify-journey`, and `test-stateful-features` when order matters. Use a separate public readback or independent oracle; retain a replayable failing history. |
| A hot path changes cost, memory, tail latency or capacity | `measure-performance` and `map-service-capacity`. Compare correct outcomes for baseline and candidate at the same open-loop load, hardware, data shape and saturation point. A timeout, dropped request or wrong answer stays in the denominator. Enforce a predeclared product budget, independent of verifier speed. |
| A deployment changes a premise of a verified claim | `maintain-proofs`, `monitor-assumptions`, `evaluate-canary` when exposed. Require fresh cohort evidence, enough samples, a drift/unknown response and an owner. A runtime check with unacceptable hot-path cost needs an alternative observer with an explicit loss-of-coverage bound. |

## 4. Plan the work on the code that will run

1. Resolve immutable IDs from the host. Identify the repository, target **ref**, base commit, ordered candidate head(s), actual combined tree, and target configuration. Read trusted rules, guides, checkers and issuer policies from the active protected revision. A proposal to change these inputs enters separate owner review; it cannot clear its own obligations. During migration check against the old policy and preview new/additive obligations.
2. Independently inventory base and combined source. Build indexes for dependencies, declared or discovered entrypoints, write capabilities, artifacts and assumptions. Traverse reverse reachability from each protected surface. Use the union of the old and new closures to catch removed writers and renamed boundaries. Inspect changes to schemas, build graphs, generated inputs, migrations, permissions and check definitions. Unsupported analysis cannot be reported as an empty set.
3. At dispatch send preliminary requirements. At integration join baseline, operator assignments, newly observed semantics and discovered obligations. A trusted `--require-guarantee LEASE-01` or its assignment-record equivalent activates the complete recipe even on an unchanged tree. A guide-only assignment delivers guidance but cannot imply a specific proof obligation. Unknown guarantee IDs hold. Retain a reason for each selection. A new writer, unknown sensitive path or a changed checker holds the affected property for the owner or a preapproved conservative check sufficient to establish it. Unrelated assignments can continue.
4. Deduplicate distinct evidence obligations by their admissible inputs, retaining all consumers. Compare each result against a frozen acceptance predicate. Record `pass`, `fail`, or `unknown` and the evidence or missing prerequisite. A signed decision includes all applicable obligations or an explicit justified scope exclusion.
5. Before publishing an actionable decision, re-resolve the current target and check both candidate identity and policy epoch. A change while work was running supersedes the old proposal. A newly discovered risk increments the controller-owned assignment generation even if the head, tree and policy are identical. Persist the new plan digest with the current pointer; a prior accepted result and a delayed green cease to authorize the action. Results for immutable inputs may still be audit records. Signs of progress, a worker's “done,” and an earlier green are never terminal decisions.

The reference [planner](planner/plan.py) parses all supported source without executing it. It models a closed subset of Python, real imports and aliases, one designated root convention, and a protected write. Dynamic dispatch or unclassified files hold. It demonstrates a forbidden **new transitive writer** created only when two changes combine. It does not infer intention, discover production SQL, prove physical permissions, or implement a general Python frontend. In production, use the build registry and compiler indexes where available, plus actual service and datastore permissions. Inventory manually administered writers separately.

## 5. Identity, receipts and reuse

Use distinct identities for the **acceptance subject** and a **check computation**. An acceptance subject is repo/tenant, target ref, base and ordered heads, exact combined tree, policy epoch, stage, configuration, controller-owned assignment generation, canonical full plan digest, and artifact digest when applicable. A rollout subject adds deployment ID, cohort and time window. Distinguish an immutable identity from a pointer to the currently actionable subject. Use a versioned canonical encoding with type/domain labels and cryptographic digests. Normalize paths and ordering by explicit schema. Avoid serializing a mutable branch name as a substitute for a commit.

A check key includes the trust namespace, check definition and oracle digest, toolchain and platform, selected source and transitive dependency digests, model/flags/bounds, relevant configuration and explicit inputs. A hermetic proof may be reusable across two trees if the trusted planner can justify the complete closure. A test against a live external service, a benchmark under unpinned load, a rollout window, unavailable provenance or an incomplete dependency graph is non-reusable across subjects. TTL alone never establishes equivalence. Default to whole-candidate execution; enable narrower reuse check by check after invalidation controls pass.

A receipt contains subject, check key, issuer/workload identity, run and attempt ID, time, typed verdict, exit/semantic result, observation artifact digests, and any relevant bounds, seeds or coverage. Verify the trusted issuer and expected inputs independently of the contributor. For a cached result, the target-specific decision records the original receipt and a new justification that its closure matches. Bind releases separately to the digest of the bytes actually consumed; follow [SLSA artifact verification](https://slsa.dev/spec/v1.2/verifying-artifacts) for builder identity, provenance and expectations. Claims about SLSA compliance require separate qualification.

For a fleet, the assignment ledger belongs to the controller outside the worker's write/credential boundary. On changes of scope, append the revised guide assignment and evidence obligations before dependent work. Associate worker receipts with their individual result trees. A separate integrator relates those trees to the combined candidate, searches for new obligations, and owns final checks. One worker's receipt can never stand in for everyone else’s application of newly relevant guides.

If discovery of the old tree cannot complete even after a repair, freeze the old failure. A qualified owner can establish a new reviewed baseline using an independent complete inventory or conservative full checks. Version this as a new authority epoch; the old evidence does not become green retroactively.

## 6. Distributed execution and publication

```mermaid
flowchart LR
    P[Trusted repo policy and current target] --> I[Determine affected guarantees]
    I --> G[Deliver guides to each worker]
    G --> C[Replan on combined revision]
    P --> C
    C --> Q[Bounded queues by check class]
    Q --> W[Isolated verification workers]
    W --> E[Immutable observations and receipts]
    C --> D[Validate evidence and current authority]
    E --> D
    D --> H[Protected merge or release gate]
    H --> M[Runtime observations and rollout decision]
```

The planner is a pure function of its inputs. Spin out read-only inventory and execution across independent repository/target partitions. The acceptance decision for one current target needs a single authoritative ordering. There is no global lock across repositories. Multi-repository release promises require an immutable manifest of all component artifact digests and a separate release decision; independently green services do not establish their compatibility.

| Operation | Who may do it | Minimum atomic or idempotent behavior |
|---|---|---|
| Admit and schedule | Controller | Enqueue each computation once per trust domain and exact key. Attach additional consumers to the same in-flight work. Charge work fairly and rotate among active tenants; give held arrivals stable IDs. |
| Claim, renew or supersede | Authoritative store | Allocate a monotonically increasing fence (generation) for a live attempt. Store time or an ordered expiry transition owns the deadline. Do not reuse generations, even after restart. |
| Complete a job | Isolated trusted runner | Write immutable results by digest. In a conditional transaction, require live fence, matching assignment, subject and expected check. Delayed or duplicated delivery cannot overwrite a successor. Untrusted candidate code may produce output files but cannot issue accepted receipts. |
| Publish final decision | Trusted integrator | In one transaction, compare current subject, policy epoch, assignment generation and full plan digest, verify the complete plan and receipts, and insert a unique decision for the subject/action. Never separate the final authority check from the write it governs. A failed transaction has no effect. |
| Reflect into hosting/deployment | Publisher with narrow authority | Use an outbox and idempotent reconciliation keyed by subject. Require the downstream merge/release interface to enforce the expected revision/artifact at effect time. If the remote outcome is ambiguous, reconcile the original key and state before retrying. Without an enforceable downstream precondition or reliable reconciliation, hold the external action. |

Use a store offering conditional, durably ordered writes on the chosen partition. An existing transactional database suffices for a first implementation. Compare-and-swap transactions in [etcd's API](https://etcd.io/docs/v3.6/learning/api/) are one alternative. Loss of quorum or ambiguous leadership may delay a decision; it must never produce independent approvals in different regions. A stale replica is acceptable for displaying progress, never for granting acceptance. Never claim “exactly once” for arbitrary external side effects. The design can enforce at most one authoritative accepted decision per immutable subject/action under the store and identity assumptions.

**Failure policy.** Persist the work ledger and decisions before acknowledging messages. Restart by reconciling assignments, outbox state, and current target, capping attempts and retaining earlier failures. Revoke compromised issuers, invalidate their receipts and requalify open decisions. A deterministic failing check remains failed until inputs or adjudication change. A flaky check is an inconclusive observation until a separately defined flake policy is met; successful retries cannot erase the failure history. A worker cannot change the oracle, discard a failure or grant its own exception. Scope exceptions require a separate accountable owner, reason, expiry and compensating control. Missing capacity or cost budget holds work; it never converts missing evidence to a pass.

**GitHub integration limit.** A commit status keyed to a head SHA cannot itself distinguish two targets or two assignment generations on the same head. An expected-head merge API call also cannot, by itself, guarantee the target/base and plan did not change. Preserve existing required checks. For a hard deployment, either freeze policy and assignments for an immutable platform-enforced candidate until the action, using a new host-verifiable candidate for a revised plan, or use a sole authorized publisher with an enforceable downstream precondition that covers the full identity. Prevent alternate mutable routes. Until one approach is verified end to end, label the new check advisory for that action. The local storage fixture proves only single-store semantics. An eligible organization-owned repository may use [GitHub merge groups](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue); its required workflows must handle the group event. Do not presume this option exists for either personal repository.

## 7. Keeping the fleet useful under load

Partition inventories by target and input digests, cache parsing and index derivation per blob/toolchain, then update affected graph components. Compare the incremental planner with periodic complete independent discovery. Any disagreement holds the affected guarantee and disables that fast path pending repair. Large strongly connected components or shared schemas can legitimately invalidate an entire partition. Set limits on recursion, expansion, memory, time and diagnostics volume. Exceeding a bound produces an explained hold or a known-sufficient full fallback.

Use separately metered queues for cheap static checks, stateful integration, proof/model checking, reserved benchmarks, and production observations. Admit work using estimated demand by resource class, per-tenant credits and a bounded global queue. Size credits from measured sustained **useful** service; do not equate agent count with compute capacity. For class j, the nominal utilization is arrival rate × expected worker-seconds per offered item / effective slots. Count retries and overhead, subtract safe reuse only after measurement, and budget burst headroom below saturation. Storage, quotas or an external API may set the actual limit earlier. Never run two noisy performance benchmarks on one reserved host and compare the numbers as if isolated.

Coalesce identical in-flight computations within a trust namespace. Cancel superseded work only after the last eligible subscriber detaches. Bound cached bytes, jobs, subscribers, payload size and retained decision state; retain enough audit data to reproduce an acceptance. Limit retries across the entire fan-out, apply backoff/jitter for transient failures, and schedule by cost and age so one hot tenant cannot consume all credits. Expensive cohorts can stop admitting *new* work while other queues continue. A held offer needs a reason, an owner or requeue condition, and an entry in the metrics. Summarize one actionable decision per affected guarantee for the builder; give individual workers the exact rules and repairs for their own scope.

**What to measure.** Record offers, admissions, timely accepted work, late decisions, holds, invalidated work, false acceptances, false holds, retries, service demand, p50/p95/p99 queues by tenant/class when sample size supports them, and stage correctness. For an open-loop load test, count each offered job from arrival, including rejects and timeouts. Measure the control plane separately from product throughput. Freeze budgets, run a cold and warm population, then test a failed worker, lost quorum, a noisy tenant and recovery. Compute accepted product changes / actual builder hours and cost per accepted change. Do not credit a cached check as another accepted change.

## 8. Lint diagnostics as the developer interface

Use the project compiler or existing linter first. Add a rule only for a documented, detectable condition with an owner and a plausible repair. If a constraint depends on scheduling or real storage behavior, use a targeted executable test or runtime predicate. Avoid superficial rules whose only purpose is to replace a prose sentence or drive the comment count toward zero. Classify operational source directives, license text and consumed documentation before a bulk migration. The number of deleted comments is an inventory measure.

A local and hosted run must expose the same ID and disposition. The executable planner emits the underlying structured diagnostic. An editor could render it as follows.

```text
src/entry_repair.py:2:19  NYE-WRITER-001  entry_repair.run can reach store.publish via helper.step.
Impact: this repair command can publish a result without an approved entrypoint.
Repair: route it through the approved ownership-checking API, or submit the new writer and its contract for policy-owner review.
Recheck: rerun the repository's writer-inventory check on the combined candidate.
```

Provide optional JSON/SARIF output for tools, stable semantic identifiers, a consistent exit code and links to examples. A working fix and a valid neighboring example belong in regression tests. Fix-its may be automatic only for verified semantics-preserving transformations. Make policy and suppressions visible to the checker owner. Time-limit intentional exceptions with a rationale and a separate owner. Roll out new noisy rules against a baseline, blocking new violations first. Run changed-file checks during editing and enforce the full affected scope at integration. Distinguish author-removable explanatory comments from text with legal, tooling or runtime meaning.

## 9. Implementation sequence and release criteria

| Increment | Proposed integration | Qualification boundary |
|---|---|---|
| 1. Shadow a single real guarantee | Add an optional sidecar manifest and trusted declarative registry. Extend `engineering-mode` dispatch with `--require-guarantee`; extend requirements to show paths, discovered edges, skills, check IDs, lawful skips, unknowns and repairs. Existing v1 installations keep their behavior when no sidecar is configured. Invalid sidecars hold on enrolled targets. | Local golden controls plus offline historical replay. No new required check or release authority. |
| 2. Produce and verify one real receipt | Use an unprivileged candidate builder and independently authenticated verifier. Store immutable receipts and compare current plan, revision and artefact at the point of action. Keep the old checks in parallel. | A real green candidate, intentional stale/wrong issuer/wrong artifact cases, plan supersession on the same code, and unchanged valid neighbor. Verify ordinary contributors cannot weaken the checker by editing their PR. |
| 3. Turn on enforcement on the declared target | Protect the verifier and integrity of its definitions through an authority separate from the candidate. Add a required context only once its current-subject semantics, missing-result behavior and host capability are verified. | Show the actual blocked and allowed controls under branch rules, independently review a legitimate repair, and demonstrate safe rollback to advisory with existing protections intact. |
| 4. Scale only when telemetry warrants it | Incremental inventory, content-addressed reusable results, single-flight execution, fair pools, and durable multi-worker leases. Preserve fresh final binding. | Compare against fresh verification on identical offered load. Test crash, retry, overlapping PRs, hot key, dependency/issuer invalidation, partition, failover and queue recovery. Exceeding an SLO prevents enlargement of the fleet; hard safety holds remain in place. |
| 5. Apply at release and rollout | Verify actual built bytes and deployed cohort, with independent signals and compatible recovery. Add the next guarantee only against measured errors or external requirements. | Wrong digest, wrong cohort, empty or stale observation, a real healthy population, and isolated failure/recovery tests. Never authorize a deployment through skill selection. |

The proposed pilot is [Rosalind wheel provenance](rosalind/pilot.md). It is distinct from the requested Rosalind comment-to-lint migration. The packaging pilot evaluates exact combined checkout, three wheel artifacts and six independent smoke outcomes. Existing PR, RC and stable publishing authority is preserved. Its shadow trial should run on consecutive eligible changes with predeclared outcomes, costs and time denominators before any make-or-break rollout decision.

## 10. Falsification and evidence

| Evidence provided with the design | Observation | What it does not establish |
|---|---|---|
| [Planner cases](planner/results.json) and [tests](planner/test_plan.py) | A documentation-only change keeps baseline. Each isolated change yields a plan. Their combined tree holds a newly reachable writer. Deleting a path still triggers the old obligation. An assigned guarantee adds enforceable checks with no changed path. | Production call-graph completeness, unmodeled languages, or actual Lean/runtime checks |
| [Runtime CLI journey](runtime/README.md) | Seven mapped actions on the released CLI distinguish a local repair from the still-faulty submitted commit and reject three misleading success signals. | Other journeys, live user traffic or global monitor coverage |
| [TLA+ and Lean checks](formal/README.md) | TLC explored 18 distinct states for one fixed code identity and two plans. Three broken guards produced counterexamples. A Lean theorem characterizes acceptance for arbitrary finite lists of checks and fails when any of three conditions is removed. | A refinement proof for the SQLite example, implementation correctness of a hosted gate, or unbounded protocol progress |
| [Finite state replay and SQLite controls](model/README.md) | Exhausted 631 reachable states and 2,579 transitions for two grants and three target snapshots. All four intentionally broken variants produced counterexamples. Two racing SQLite publishers produced one durable acceptance. A separate same-code regression tests stronger plan generations. | Unbounded liveness, arbitrary process counts, network partitions, a production database or an external merge API |
| [Queue experiment](capacity/README.md) | Eight frozen workloads, two arms, 16 slots. In one 180-offer mixed workload, timely decisions rose from 32 to 173 and worker-seconds fell from 2,760 to 2,000. With unique inputs planning cost an extra second per decision. At 1,440 offers neither arm met the deadline for any offer. | Real arrival/service distributions, production SLOs, scale to a particular fleet size, or productivity gains |
| [Local planner timing](planner/timings.json) | Three serial cold full plans per size. Measured two actual parses and reverse traversals over synthetic chains of 1,002, 10,002 and 25,002 modules per tree. Fixture construction and network I/O excluded. | Real repository scan time, cache performance, parallel speedup or distributed latency |
| [Rosalind replay](rosalind/replay.json) | Two eligible synthetic handoffs and eight deliberately broken handoffs use generated archive bytes, three targets and six interpreter results. Each gets the independently specified disposition. | A prospective release, human-hours saving, or wheel provenance on a live hosted run |

The release-blocking question is whether the real authority rejects the wrong result **and** accepts the legitimate neighbor with bounded delay. Preserve counterexamples and valid alternatives. If an invariant is missed in production, add the missing discovery path or executable check under an owner, then measure its impact on all affected workers.
