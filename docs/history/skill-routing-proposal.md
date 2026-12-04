# Making NyeStack skills show up in the work

> Historical design note for the pinned baseline. The shared instructions, skill routes and protected handoff are now shipped. Use the [current README](../../README.md) for operating instructions.

**Proposal based on published NyeStack revision [481bd29](https://github.com/logannye/nyestack/tree/481bd29b9fb55cf4f9672fdab68941018c4449a9).** The decision is how to make ordinary requests reach the right skill and produce useful verification evidence.

## What the current stack establishes

- The 52 skills are packaged and discoverable. The [main router](https://github.com/logannye/nyestack/blob/481bd29b9fb55cf4f9672fdab68941018c4449a9/skills/engineering-mode/SKILL.md) names 38 of 51 specialists across the file. Other skills can still be reached through descriptions or other guides.
- The [published worker brief](https://github.com/logannye/nyestack/blob/481bd29b9fb55cf4f9672fdab68941018c4449a9/skills/coordinate-workers/SKILL.md#L8-L16) already carries the starting revision, write scope, interface commitments, acceptance check and expected output. The published brief at that revision could be more explicit about the required skill.
- The package workflow checks installed bytes, skill catalogs, exercises and unit tests. The [Rosalind pilot](../rosalind-pilot.md) supplied the selected guides to the workers. Neither establishes what a new agent will choose for an ordinary request.

## Proposed common instructions

> When a request has several engineering stages or its route is unclear, start with `engineering-mode`. For a focused task with a clear specialist, open that skill directly. Use ordinary project checks for a trivial change unless a specific condition applies.
>
> Before acting, identify the observable outcome, the authorized scope and the check that can settle it. Follow the applicable skill when its condition appears, including halfway through the work. Give delegated workers their skill or applicable project check, owned scope, expected output and acceptance test.
>
> Apply `comment-code` to each touched shipped source file and its functions. Give shared changes one integration owner. Before marking consequential work accepted, obtain independent evidence for the actual revision or artifact. On failure, repair and rerun within scope, or report the missing evidence or decision. Never infer permission to merge, deploy or contact someone from skill selection.

Package this block once and show the exact edits needed to adopt it. Support a repository-owned Codex instruction and a verified Claude Code equivalent, including a local import where appropriate. Offer a personal default for the builder’s own machines. Preserve repository-specific build and execution rules. A preview, idempotent update, drift check and removal of only NyeStack-owned text make adoption reversible. Check fresh sessions from a repo root, a nested working directory and a delegated worker. CLI listings alone cannot confirm effective instructions. See the [Codex instruction guide](https://developers.openai.com/codex/guides/agents-md/) and [Claude Code instruction and import guide](https://code.claude.com/docs/en/memory).

## Where skills need refinement

Start each easily confused skill description with an observable condition. In the body give its closest alternative, the evidence it should produce, and the condition for returning to the parent task. Maintain the comprehensive index in one place, with coverage checked against the installed names. Keep `engineering-mode` short and link to the detailed index. A worker only needs to open the guides relevant to its decision. [Codex documents how descriptions drive implicit skill selection](https://developers.openai.com/codex/skills/).

| Circumstance during work | Preferred route | Evidence or exit condition |
|---|---|---|
| One reproducible failure in an export | `diagnose-defect` | Distinguishing reproduction and the first broken promise. |
| Several workers reproduce the same failing end-to-end case | `partition-failures`, then `coordinate-workers` only for separable work | An independently reproducible condition per owner and retention of the full regression. |
| A callback may succeed before its acknowledgment is lost | `design-retries` | An interrupted attempt reconciles the original operation or stays unresolved without resending. |
| Distinct writers race over shared state | `design-concurrency` | The conflicting history is exercised and the accepted state preserves the invariant. |
| A change adds or alters shipped functions | `comment-code` on the touched scope | Final file/function coverage and a correct explanation of each consequential decision. |
| Separately green branches are ready to combine | `gate-integration` | Required checks for the exact combined candidate. A stale result leaves acceptance open. |
| A release is qualified and the question changes to increasing exposure | `evaluate-canary` | Cohort observations and an advance, hold or recover recommendation within existing authority. |
| The same verified mistake recurs, or the work has become an exact repeated transformation | `prevent-recurrence` for a safeguard or `automate-change` for a generator/checker | The rule catches the known mistake, lets a legitimate neighbor through and earns its maintenance cost. |
| A prose typo happens to mention queues or retries | Ordinary documentation check | Correct text and unchanged behavior. No mandatory protocol exercise. |

At dispatch, use the project’s existing task format. Add a primary skill and the reason it applies. Name the result the next person or system will inspect. On return, capture the revision, independent check, result and unresolved condition in the normal handoff. Avoid a separate form for trivial work. A framework should disclose missing tools or skills and may use an equivalent repository check when justified. A required check that could not run remains open.

## What to enforce

In each adopting repository, reuse its authoritative test runner and protected merge/release configuration. For a genuine architectural boundary, add the narrow lint or contract test that rejects an actual violation. For combined work, associate CI results with the tested checkout or immutable build. Protect critical checks and credentials from unilateral changes by the implementation worker. Verify the required result at the action boundary. Turn a failed check into a useful diagnostic and rerun after a repair. Set a bounded retry policy for expensive paths. Escalate unclear intent, absent authority, or evidence the worker cannot obtain.

`comment-code` already specifies file- and function-level explanations. Where a language parser can reliably enumerate shipped changes, use it to flag missing coverage. Keep generated or unparsed items explicit and avoid repository-wide backfill for every small edit. A separate reader checks meaning. For a stale-worker fix, the reader should be able to explain why the generation check and result write must be atomic, and predict what breaks if they are separated. A filled docstring alone cannot pass that quality check.

## First release experiment

1. Freeze unhinted cases, expected behaviors, allowed alternative routes, critical failures and spending limits before revising the routing text. Compare the current release against the revision within each client. Use the same model, client, tools, permissions, tasks and concurrency within each comparison.
2. Include a focused edit, a close but inapplicable skill, a task that changes after discovery, an isolated child worker, an unavailable skill, a harmless alternative, a stale green check, and an incorrectly approving reviewer. Include the project’s hosted-only build rule. Use disposable fixtures and no production credentials.
3. Run the unhinted and explicitly named versions in separate fresh sessions. An explicit pass with an unhinted failure points toward startup or selection. Failure in both warrants inspecting skill instructions, tooling, and the grader. Account for repeats and all eligible cases. Keep unseen paraphrases out of the workers’ context.
4. Grade skill selection, observable behavior and unsupported claims separately. Record actual loading where the client exposes it. A final assertion that a skill was used does not prove loading. A different valid route can still complete the work correctly. Report missed critical conditions, unnecessary routes, first-pass acceptance, cost, time and retries per client.
5. Keep cheap index and package checks on PRs. Run the metered behavioral suite for routing changes and before enabling a stronger default. Zero observed critical misses in that suite is a proposed release gate for the tested scope. A pilot on consecutive real changes with measured builder time and subsequent repairs is needed to claim more throughput.

**First PR.** Ship the portable instructions, the worker-brief change, a compact set of high-risk routing distinctions, and fresh-session acceptance cases for both clients. Expand route coverage where the baseline shows confusion, and enforce repository-specific safety properties at the point where an incorrect result could actually ship.
