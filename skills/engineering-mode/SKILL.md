---
name: engineering-mode
description: Route multi-stage engineering work or an unclear decision. Reassess when evidence, risks or delivery stage change. Go directly to the specialist for one clear decision.
---

# Route engineering work through delivery

Pin outcome, authority, revision, consumer and acceptance evidence. Follow local ownership, build, test and release rules, including protected and remote checks. Use a trusted installation. Never execute a router on the strength of a project file alone. No project configuration is required to start.

## Start in any project

- Routine work without a specialist decision → ordinary project checks. Quoted terms alone do not change the task.
- One clear decision → open its guide directly.
- Mixed or unclear work → run the [planner](references/decision-routing.md). Separate independent decisions. Supply trusted directions via `--query` or private `--task FILE`. Pass file observations separately via `--signal FILE`. Include trusted policy and planned write paths where applicable.
- Resumable or parallel work → use a private [controller session](references/route-sessions.md) when available. Check status before assigning or resuming. Preserve owners, dependencies, attempts, next checks and stop conditions. Reconcile uncertain effects before retrying.

```sh
router="$HOME/.agents/skills/engineering-mode/scripts/route.py"
python3 -IB "$router" plan --brief --query "Can an older app read these exports?"
python3 -IB "$router" show assess-impact --brief
python3 -IB "$router" open assess-impact
```

Use the actual trusted path. `plan --brief` gives selection JSON. Keep every requirement, incident rule and ordering edge. Inspect alternatives and exclusions. Resolve questions from evidence and rerun with confirmed `--fact` or `--require`. Suggestions can miss. Check `facts`, `catalog --brief`, `catalog --brief --family "Design the change"` or the [specialist index](references/skill-routes.json) as needed.

Optional `--proofs` adds provisional IDs and counts. Observation counts never establish reuse. Repeat with `--json` in place of `--brief` for reasons, full diagnostics, requested leads and evidence. Keep private plans local. Pass only approved fragments to workers. Use [compact reads](references/machine.md) for roadmap IDs, exact expansion, dependency paths and local batch recovery.

`show NAME --brief` describes the contract and resource checks. **Read every applicable guide in full before its decision**, including confirmed extensions. Use `open NAME` even for guides absent from the client menu. Missing prerequisites block the affected action. Missing result checks keep the conclusion open. Continue independent permitted work.

For a Lean source, typed transfer or withdrawal, use [intake](references/intake.md) after the private Atlas search. Keep the optional library profile separate from core admission.

## Choose the next check

Apply each matching route. Use the linked decision tables to resolve specific research procedures.

- Any System One implementation including indirect Jev use → start with `build-with-system-one` and `verify-contracts`. Run the planner even for one decision and again after tracing consumers. Confirm capabilities and require all applicable [entry guides](../build-with-system-one/SKILL.md).
- Failure or supplied profile → `diagnose-defect`. Match capture, build and symbols. Saved trace alone → no new load or edits. Independent reproducers → `partition-failures`. Recurrences → `prevent-recurrence`. Repeated transformations → `automate-change`.
- Architecture → `architect-systems`. Storage, queries, migrations or database recovery → `engineer-databases`. Algorithms, arithmetic or measured hot paths → `design-algorithms`, `verify-numerics`, `optimize-kernels` respectively.
- Performance comparisons including saved numbers → `measure-performance`. Freeze the baseline and confirm tuning on fresh traffic. Sustainable capacity → `map-service-capacity`. Live exposure → `evaluate-canary`.
- Shared interfaces → `design-interface`. Overlapping versions or persisted state → `assess-impact`. Replacement or retirement → `migrate-interface`.
- Shared guarantees → `compose-guarantees` before dispatch and on the combination. Parallel work → `coordinate-workers` with budget shares and checks. Shared mutable resources → `isolate-workspaces`.
- Uncertain effects → `design-retries` before resending. Competing writers → `design-concurrency`. Interleavings → `verify-protocol` with actual adapter operations. Proof obligations → `verify-contracts` with implementation links. Changed premises → `maintain-proofs`.
- Shipped first-party source or repeated source rules → `enforce-lint-rules`. Check during editing. Diagnose location, failure, consequence, fix and recheck. Test failing and allowed neighbors in protected CI. Consequential logic still unclear → `review-readability`.
- Agent decisions, routing or reduced supervision → `qualify-agent-workflows`. Compare timely guide use and outcomes against incumbent and unrelated control. Skip trials for spelling alone.
- Human interfaces → `design-user-experience`. First use → `validate-workflow`. Technical drawings, 3D scenes, interaction → `draft-engineering-drawings`, `render-3d-scenes`, `design-responsive-interactions` respectively.
- Consequential behavior or interrupted saves → `verify-journey` with independent readback. Other writers → `map-guarantees`. Action order → `test-stateful-features`.
- Native lifetimes, ordering, crash consistency → `verify-memory-safety`, `verify-atomics`, `verify-failure-atomicity` respectively. Permission and disclosure boundaries → `enforce-authority` and `protect-data-flow`.
- Population coverage → `reconcile-data`. Cached, incremental or checkpoint reuse → `verify-incremental-computation`. Apply both when both matter.

## Research and formal work

Every coordinator and worker doing NyeStack computational or scientific research must follow the [private Atlas procedure](references/knowledge.md#connect-formal-work-to-the-private-research-atlas), including for small Lean changes and verification. Search before strategy. For bounded Lean search, stalled premises, reuse and controlled comparisons follow the [discovery protocol](references/discovery.md). Check compatibility in the recipient. Preserve reproducible machine-readable findings, limits and failures. Register and verify readback before handoff. Keep unsupported uses pending locally.

- Research, ML, empirical inference, study governance, critique and publication → [research decisions](references/research.md). Study design → `design-research-studies`. General proof → `develop-mathematical-theory`. Use [mathematics](references/mathematics.md), [computer science](references/computer-science.md), [physics](references/physics.md), [formal physics](references/formal-physics.md) and [verification](references/science.md) for their respective decisions.
- For [dynamics and probability](references/systems.md), fix update order, clock, input law and observation. Separate first hit, endpoint and persistence. Select [regulation](references/cybernetics.md), [interactions](references/interactions.md), [resilience](references/resilience.md), [adaptation](references/adaptation.md) or [organization across scales](references/organization.md) by claim.
- [Engine answers](references/engine-read.md) → independently pin request, theory, checkpoint and provider. Compose only at the checked type. [Methods](references/engine-methods.md) → preserve goals, constraints, costs and ordered premises. [Structural search](references/frontier.md) → one owner, bounded authorized fragments, qualified workers, alternatives and substitution checks. Receipts convey no authority.
- [Shared structures](references/science-foundations.md) and [proof library](references/foundations.md) → inspect assumptions and counterexample, replay and check exact use. [Restarts](references/transfer.md) → scheduling advice only after checking grants, order, returns, support and charges. [Recovery](references/engine-observation.md) → check decoder, direction, units and horizon.
- [Disclosed cases](references/engine-study.md) → test corrections and remove dependent hints. Before changing selection [compare independently](references/engine-qualification.md) under a prior plan. [Journal use](references/engine-use.md) → pin selection and full shadow receipt. Reconcile original intent at current tip. Recheck support and permission every use. A changed selection requires a fresh grant.

## Close the feedback loop

Replan after inspection, changed facts, failures, shared resources, delegation, risks and stage changes. Retain prior duties. For [managed dispatch](scripts/skill_gate.py), pass `gate_args` as arguments with the same inputs and all known obligations. Update assignments before newly affected steps. Strict delivery requires a fresh assignment and complete receipt. Reopen failures before replacing workers. Verify results separately.

Match checks to the real consumer and exact inputs. Preserve first failures, repair and independently retest. Use negative controls and valid alternatives. Synthetic checks cover only their fixtures. For durable reuse, check [formal scope](references/knowledge.md#find-a-formal-example), [replay dependencies](references/knowledge.md), [bind exact outputs](references/knowledge.md#bind-an-output-to-a-consumer) and issue a fresh decision. [Inspect destinations](references/project-adoption.md) before writes. Require [transfer conditions](references/knowledge.md#one-approved-public-transfer) across projects.

Use one integrator. Reconcile every assignment and rerun combined checks under `gate-integration`. For enrolled guarantees use the [trusted gate](references/verification-gate.md) and [verifier](scripts/verification_gate.py). Match context, head, stage and assigned guarantees across gates. Check uncovered writers. A changed plan, revision or configuration reopens affected evidence. Release artifact or deployment → `qualify-release`. For authorized rollout define health signal, window, stop and recovery.

Report stage, subject, revision, evidence, failures, open decisions, owners and next checks. Stop at the requested scope. Selection, delivery and earlier approvals grant no further authority.
