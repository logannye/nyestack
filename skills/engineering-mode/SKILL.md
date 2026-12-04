---
name: engineering-mode
description: Route a multi-stage engineering task through the relevant NyeStack skills and verify its requested delivery outcome. Use to coordinate a feature, integration, or release when the next engineering step depends on risk and scope.
---

# Route engineering work through delivery

Identify the requested end state, the customer or caller who can observe it, and the actions already authorized. Inspect current ownership and the project's build, test, and release conventions. A small reversible edit usually needs only the normal repository checks. Choose additional skills where their evidence could change the decision.

| Decision | NyeStack skill to use |
|---|---|
| Which recurring tasks can run with less supervision? | `qualify-agent-workflows` to test the workflow and its exceptions against an independent grader |
| Which initiatives fit the builder's review and compute budget? | `allocate-work` to decide what enters the queue |
| What interface or state model allows the parties to work independently? | `design-interface` or `model-domain` |
| How can CI forbid a dependency, cycle, or cross-layer write? | `enforce-architecture` |
| Does a low-level component warrant Rust, and what would show it meets its production constraints? | `design-rust-systems` |
| What evidence should a TypeSafe Jev or System One judgment read, and which primitive fits? | `design-system-one-questions` |
| How does the app call Jev, then use its answers safely across a workflow? | `integrate-jev-api` for transport and `compose-system-one-workflows` for decisions and effects |
| Is a decision-model change accurate enough for this population and action? | `evaluate-system-one-decisions` |
| Is an assessment or benchmark item fairly gradable from the evidence its respondent sees? | `validate-assessment-items` |
| Do the assessment forms or benchmark runs actually cover the intended population and cases? | `audit-assessment-blueprints` |
| Does a simulator reproduce the relevant behavior of an external system or procedure? | `test-simulation-fidelity` |
| How should dependent changes land and who owns integration? | `plan-delivery`, then `coordinate-workers` if work is divided |
| Can workers reset and retire their test environments without affecting each other? | `isolate-workspaces` |
| Are several workers chasing the same integrated failure? | `partition-failures` to expose separate reproducers and interactions |
| How many agents can this repo integrate without growing the queue or sacrificing quality? | `coordinate-workers` for its capacity experiment |
| Does an invariant hold as a user repeats, interrupts, or reorders actions? | `test-stateful-features` for generated sequences on a running product |
| What does a caller actually receive? | `verify-journey` for execution, `test-contract` for test quality |
| Which consumer could break or which assumption warrants a proof? | `assess-impact`, `challenge-change`, or `verify-contracts` |
| Which paths can break a critical promise, and can its decision logic be isolated? | `map-guarantees`, then `design-verified-core` where useful |
| Can we check a solver's answer or a protocol's behavior under failure? | `certify-results` for an individual answer or `verify-protocol` for a sequence of events |
| Do the agents' changes preserve each other's contracts on the merge candidate? | `check-refinement` for compatibility and `gate-integration` for required checks |
| Will the evidence apply to the released package and the environment where it runs? | `qualify-release`, then `monitor-assumptions` for premises that can drift |
| How much useful traffic can the service sustain for this request mix? | `map-service-capacity` |
| Should an exposed canary advance, hold or recover? | `evaluate-canary` |
| Can the product actually recover within its time and data-loss objectives? | `rehearse-recovery` |
| Does the change meet the service objective? | `measure-performance` |
| Did a local build or download stop because its volume is low on space? | `recover-disk-space` to find the likely producer and reclaim released outputs on the affected volume |
| What does the founder need to decide? | `founder-brief` |

Use the host's skill loader or read the chosen skill's `SKILL.md` from the installed collection. If a companion is unavailable, carry out the applicable repository workflow and state any missing evidence.

For recurring work, give authors the fast acceptance checks before opening the PR. Reserve combined-candidate checks for the point where their inputs exist. Reuse evidence only when its inputs still match.

When writing code that will ship, apply `comment-code` to each touched source file and its functions while the design decisions are fresh. If several agents divide the work, each documents its changes and the integration owner reconciles overlapping explanations. Check the full shipped source inventory before claiming release-wide comment coverage.

For multi-contributor changes, name one integration owner and exercise the critical journey on the actual combined revision or build. A passing API branch and a passing UI branch can still disagree on a field name. Recheck affected behavior after changes to the base, dependencies, or runtime configuration.

Stop at the stage the user requested. Distinguish checks passed, merged, deployed, and observed healthy. For an authorized rollout, identify the health signal, observation window, stop condition, and available rollback or forward recovery. Record the deployed artifact and environment before attributing a health observation to this release.

Return the reached stage, revision or artifact, decisive evidence, and the next unresolved dependency. A request for design or review ends with that deliverable.
