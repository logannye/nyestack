---
name: engineering-mode
description: Start here for multi-stage engineering work, an unclear skill choice, or a change of risk or delivery stage. Route each applicable decision to its NyeStack specialist and verify the requested outcome.
---

# Route engineering work through delivery

Identify the caller-visible outcome, the actions already authorized, the starting revision and what evidence would settle the task. Follow the project's ownership, build, test, and release rules. For a focused task with an evident specialist, open that specialist directly. Use this router for multi-stage work, an unclear selection, or newly discovered circumstances that change the work.

## Apply the skills that match

1. Honor skills the user explicitly requests. For each engineering decision, identify which specialist conditions apply. Consult the [complete specialist index](references/skill-routes.json) when the choice is unclear. Each entry gives the triggering circumstance, expected evidence and a nearby alternative. A keyword in a request is insufficient by itself.
2. Open each applicable skill through the native client or read its installed `SKILL.md` in full before performing the work it governs. Carry out the relevant steps within the authorized scope. In a design-only task, return the design and the unexecuted validation plan. The apparent ease of a change does not waive a matching skill. If no specialist applies, use normal repository checks.
3. Before delegating, accepting work, or moving to another delivery stage, check whether the facts now activate another skill. Repeat this check at a failed test, an unexpected side effect, or discovery of shared state. Apply a newly relevant guide before continuing the affected work. Open only the guides relevant to the decisions at hand.
4. Reuse an existing deterministic check, protected CI job, or prior result **when it satisfies the guide's requirement for the actual inputs**. Identify the command or evidence that supports the claim. If the required guide cannot be loaded, report its name and the limitation. If a required check failed or could not run, record the missing evidence. Keep the affected acceptance decision open while continuing independent authorized work.

## Choose the next check

| Observed circumstance | Required route and result |
|---|---|
| One failure or a supplied profile | Start with `diagnose-defect`. Match the capture to its build. Find the first divergence. Use `partition-failures` if multiple investigators need separate reproducers. |
| A performance claim or tuning request | Use `measure-performance` to check useful work, load and limiting resource. For tuning, reproduce, freeze the comparison, test one mechanism at a time and confirm on untouched traffic. Stop at the agreed limit. Proofreading a latency label needs no benchmark. |
| A change to agent decisions or routing | Use `qualify-agent-workflows` to compare against the incumbent, including an unrelated control. Measure selection separately from the outcome. Ordinary spelling edits need no trial. |
| A timeout may follow a successful external action | Use `design-retries` to reconcile the original request. Distinct legitimate writers competing for shared state call for `design-concurrency`. A prose typo that mentions a retry can use ordinary documentation checks. |
| Find or prevent repeated failures | Use `prevent-recurrence` to rank causes by independent incidents to guide a review, or reject the reproduced mistake and admit its legitimate neighbor. Use `automate-change` for a repeated transformation with an independently checkable result. |
| Work is split across workers | Use `coordinate-workers` for allocation of ownership, skill assignments and the integrated handoff. If they share a mutable store, queue or background service, use `isolate-workspaces` before depending on independence. |
| A change adds or modifies first-party source that ships, or reviewers keep repeating a source rule | Open `enforce-lint-rules`. Run the project's applicable checks while editing. Turn mechanically checkable guidance into an actionable diagnostic and verify failing and allowed cases in protected CI. Use `review-readability` if a reader still cannot trace a consequential decision. |
| A model feeds a technical drawing, 3D view or interactive editor | Use `draft-engineering-drawings` for dimension sources and sheet accuracy, `render-3d-scenes` for the image and object selection, and `design-responsive-interactions` for input feedback and reachability. When views share a model, compare the same revision and feature across them. |
| An interrupted save or uncertain visible effect | Use `verify-journey` on the real control. Reconcile uncertain writes with `design-retries` before replay. Check independent readback and a valid neighbor. Use `map-guarantees` for other writers or `test-stateful-features` for action order. |
| A promise depends on concurrent state transitions or on a precise mathematical decision | Use `verify-protocol` for interleavings and actual adapter operations. Use `verify-contracts` for the theorem about a decision and its connection to shipped code. Reopen changed premises with `maintain-proofs`. Some changes require both kinds of evidence. |
| Separate changes are ready to merge | Use `gate-integration` to match required checks with the exact combined revision. A release artifact or target configuration brings in `qualify-release`. An already exposed canary brings in `evaluate-canary` for the exposure decision. |

For longer tasks, put the next observation, who owns it and what would stop the work in the plan. Revisit the route as evidence arrives. Stop at the requested stage. A read-only diagnosis ends with its evidence, even if the repair looks straightforward.

## Close the feedback loop

Give authors the fast project checks before integration. For a consequential result, obtain an observation independent of the implementation's assertions. Use the public consumer surface or authoritative recipient when that is where the promise can fail. When appropriate, check that the verifier rejects a plausible wrong implementation and accepts a valid alternative. Repair a failure and rerun within scope, preserving the original failure and the revision each result describes.

When the project uses the [managed skill gate](scripts/skill_gate.py), include the required skills in the dispatch input and supply the evidence it requires. The gate can reject missing obligations for configured changes. It cannot establish private reasoning or discover every task condition. Reading this guide or passing that check does not discharge a specialist's work.

If a project has enrolled guarantees, consult the [verification gate guide](references/verification-gate.md). Use the trusted controller's [planner and evidence checker](scripts/verification_gate.py) to identify the checks for this stage and combined candidate. Add obligations discovered during the work to the trusted assignment. Keep reviewing dependencies or writers outside its declared path coverage. Reading these instructions or installing this script does not configure a required status on the hosting service.

Give shared changes one integration owner. Reconcile each worker's applied skills and returned evidence, then check the combined revision when integration is in scope. A change to the head, base, artifact or relevant configuration can invalidate a previous result. For a permitted rollout, identify the health signal, observation window, stop condition, and recovery path.

Hand back the reached stage, the acceptance check and its result, the tested revision or artifact, and what remains open. A design or review request ends with that deliverable. Skill selection grants no additional permissions.
