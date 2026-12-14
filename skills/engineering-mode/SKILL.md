---
name: engineering-mode
description: Route multi-stage engineering work or an unclear decision. Reassess when evidence, risks or delivery stage change. Go directly to the specialist for one clear decision.
---

# Route engineering work through delivery

Identify the outcome, authority, revision and evidence needed. Follow project ownership, build, test and release rules. For one clear decision go directly to the specialist. Use this router for multi-stage work or uncertainty.

## Apply the skills that match

1. Honor explicit skill requests. Identify each decision. If a file reveals what needs deciding, select the specialist then, before drawing a conclusion or acting. For an unclear choice, consult the [specialist index](references/skill-routes.json) for the trigger, evidence and closest alternative. Follow a cross-reference when its decision arises. Examples, labels and neighboring routes alone do not create obligations.
2. Open the applicable guides through the client or read their installed `SKILL.md` files in full. Perform the relevant steps within scope, including on small changes. A design request ends with the design and remaining validation plan. Use normal project checks if no specialist applies.
3. Recheck on a failed test, unexpected effect, shared resource or change in stage, and before delegating or accepting work. Retain earlier obligations that still apply. Open only newly relevant guides. For example, a lost delivery receipt and a stale merge check require separate decisions. Reconcile the delivery and independently verify the current combined revision.
4. Reuse an existing deterministic check, protected CI job, or prior result **when it satisfies the guide's requirement for the actual inputs**. Identify the command or evidence that supports the claim. If the required guide cannot be loaded, report its name and the limitation. If a required check failed or could not run, record the missing evidence. Keep the affected acceptance decision open while continuing independent authorized work.

## Choose the next check

| Observed circumstance | Required route and result |
|---|---|
| One failure or a supplied profile | Use `diagnose-defect`. Match the capture, build and symbols. For a saved trace, report what it supports without new load or edits. Use `partition-failures` if multiple investigators need separate reproducers. |
| Choosing or revising how a system divides work and state | Use `architect-systems` to trace a caller and competing work, locate the first constraint and predict what limits the proposed design next. Use `map-service-capacity` to size a fixed layout. |
| A result depends on how a database stores, retrieves or changes data | Use `engineer-databases` for keys, query results and plans, live backfills or recovery. Identify the engine behavior protecting the result and an example that could disprove it. An unchanged data API alone needs no database review. |
| Comparing performance, including saved numbers | Use `measure-performance`. Check equivalent work, realized load and the limiting resource. For tuning, freeze the baseline and confirm on untouched traffic. Use `map-service-capacity` for sustainable admission. Use `evaluate-canary` for live exposure. |
| Scientific discovery, a computational study or a manuscript | Use the [research guide](references/research.md) to select by question and claim. For a study design start with `design-research-studies`. For a general proof use `develop-mathematical-theory`. |
| A change to agent decisions or routing | Use `qualify-agent-workflows` to compare against the incumbent with an unrelated control. Score selection and outcome separately. Skip trials for spelling edits. |
| Scientific stewardship and publication | Use `review-research-ethics` for permitted study uses, `challenge-research` for independent critique, `write-research-papers` for drafting, `audit-paper-claims` for traceability and `prepare-research-submissions` for the exact package or rebuttal. |
| ML research | For a change in optimization use `study-training-dynamics`. For forecasts use `test-scaling-laws`. For internal circuits use `test-model-mechanisms`. For score validity use `validate-benchmarks`. For model and tool attribution use `evaluate-reasoning-agents`. |
| Learning methods | For encodings use `design-representations`. For generator distributions and sample quality use `study-generative-models`. For feedback training use `study-post-training`. For training data selection use `study-data-value`. |
| Empirical claims | Use `identify-causal-effects` for interventions, `evaluate-sequential-decisions` for policy returns, `stress-test-generalization` for transfer and `validate-scientific-ml` for learned solvers. |
| Mathematical research | For sample complexity use `develop-learning-theory`. For posteriors use `validate-probabilistic-inference`. For coding limits use `apply-information-theory`. For computational bounds use `prove-complexity-bounds`. Use `prove-uniform-bounds` for constants across scales and `analyze-quantum-spectra` for energies and observable spectral weight. To find laws in examples use `discover-conjectures`. |
| Scientific verification | Use the [verification guide](references/science.md) for proof replay, symbolic calculation, constraints, finite search, optimality, numerical enclosures, stability, differential equations, model properties and statistical error across trials. |
| Mathematical physics | For lattice calibration and renormalization steps use `calibrate-lattice-models`. Use `audit-fermion-algebra` for fermionic signs and sectors, `check-field-reconstruction` for reflection positivity and relativistic locality, and `identify-quantum-subsystems` for tensor factors defined by observable algebras. |
| Limits and geometry | Use `control-renormalization-flows` for repeated renormalization and error growth, `establish-continuum-limits` for convergence and uniqueness under refinement, and `test-emergent-geometry` for metric information determined by partial measurements. |
| A timeout may follow a successful external action | Use `design-retries` to reconcile the original request. Distinct legitimate writers competing for shared state call for `design-concurrency`. A prose typo that mentions a retry can use ordinary documentation checks. |
| Find or prevent repeated failures | Use `prevent-recurrence` to rank independent incidents by cause. For a repair, reject the mistake and admit a legitimate neighbor. Use `automate-change` for a repeated transformation with an independently checkable result. |
| Changing a shared interface | Settle open shapes and recovery with `design-interface`. If versions coexist or records persist, use `assess-impact` to test affected readers, including rollback. Use `migrate-interface` for replacement and retirement. |
| Work is split across workers | Use `coordinate-workers` for ownership, skills, shares of any common budget and the integrated handoff. If they share a mutable store, queue or background service, use `isolate-workspaces` before depending on independence. |
| A change adds or modifies first-party source that ships, or reviewers keep repeating a source rule | Open `enforce-lint-rules`. Run the project's applicable checks while editing. Turn mechanically checkable guidance into an actionable diagnostic and verify failing and allowed cases in protected CI. Use `review-readability` if a reader still cannot trace a consequential decision. |
| Designing, building or reviewing a surface people use | Use `design-user-experience` for the task, character, hierarchy, controls and recovery. Inspect the actual presentation and a constrained case when implementing. Use `validate-workflow` for first-use evidence and `design-interface` for APIs. |
| A model feeds a technical drawing, 3D view or interactive editor | Use `draft-engineering-drawings` for dimension sources and sheet accuracy, `render-3d-scenes` for the image and object selection, and `design-responsive-interactions` for input feedback and reachability. When views share a model, compare the same revision and feature across them. |
| An interrupted save or uncertain visible effect | Use `verify-journey` on the real control. Reconcile uncertain writes with `design-retries` before replay. Check independent readback and a valid neighbor. Use `map-guarantees` for other writers or `test-stateful-features` for action order. |
| A promise depends on concurrent state transitions or on a precise mathematical decision | Use `verify-protocol` for interleavings and actual adapter operations. Use `verify-contracts` for the theorem about a decision and its connection to shipped code. Reopen changed premises with `maintain-proofs`. Some changes require both kinds of evidence. |
| Several components, agents or versions jointly supply one guarantee | Use `compose-guarantees` before dispatch and on the combined change. Test whether every local obligation can hold while the caller still loses. Cover mixed versions, rollout peaks and shared state where relevant. |
| Native state can outlive its owner or depend on hardware ordering | Use `verify-memory-safety` for allocation and reclamation, `verify-atomics` for shared-memory publication and `verify-failure-atomicity` for durable state after a crash. |
| Access or confidential data crosses a boundary | Use `enforce-authority` to check permission at the effect and `protect-data-flow` to bound what each recipient can observe. |
| A data import or publication may have lost, duplicated or misassigned inputs | Use `reconcile-data` to compare against the original population. A static inventory needs only this check. |
| A cache, index or checkpoint reuses previous work | Use `verify-incremental-computation` to compare against a fresh computation at the same cutoff. Add `reconcile-data` only when source coverage is also in question. |
| A computation changes | Use `design-algorithms` for algorithm choice and work bounds, `verify-numerics` for arithmetic or threshold fidelity and `optimize-kernels` to tune a demonstrated hot path. |
| Separate changes are ready to merge | Use `gate-integration` to match required checks with the exact combined revision. A release artifact or target configuration brings in `qualify-release`. An already exposed canary brings in `evaluate-canary` for the exposure decision. |

For longer tasks, plan the next observation, its owner and the stop condition. Revisit the route as evidence arrives.

## Close the feedback loop

Give authors the fast project checks before integration. For a consequential result, obtain an observation independent of the implementation's assertions. Use the public consumer surface or authoritative recipient when that is where the promise can fail. When appropriate, check that the verifier rejects a plausible wrong implementation and accepts a valid alternative. Repair a failure and rerun within scope, preserving the original failure and the revision each result describes.

For [managed dispatch](scripts/skill_gate.py), pass known obligations with `--require`. If a worker discovers a new one, update the assignment before the affected step. In strict delivery mode use a fresh assignment and receipt covering all required guides. Verify the outcome separately. A delivery record only establishes which guides were supplied.

If a project has enrolled guarantees, consult the [verification gate guide](references/verification-gate.md). Use the trusted controller's [planner and evidence checker](scripts/verification_gate.py) to identify the checks for this stage and combined candidate. For a committed integration handoff, supply the same `--context`, `--head`, `--stage` and assigned guarantees to the skill gate so it includes the current plan’s guides. Add obligations discovered during the work to the trusted assignment. Keep reviewing dependencies or writers outside its declared path coverage. Reading these instructions or installing this script does not configure a required status on the hosting service.

Give shared changes one integration owner. Reconcile the assigned work with the returned results, including missing workers and checks. Carry forward each open decision with its owner, input revision and next check. Run the shared check on the combined revision when integration is in scope. A change to the head, base, artifact or relevant configuration can invalidate a previous result. For a permitted rollout, identify the health signal, observation window, stop condition, and recovery path.

Hand back the reached stage, the acceptance check and its result, the tested revision or artifact, and what remains open. A design or review request ends with that deliverable. Skill selection grants no additional permissions.
