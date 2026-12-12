---
name: gate-integration
description: Use before accepting a combined change, or when a gate can pass without the required checks. Bind the evidence to the exact head, base and combined checkout. Separate branch checks cannot establish the integration result.
---

# Gate integration

Identify the candidate that would actually merge or ship. Capture its combined commit or tree, base, build configuration and, for a built release, artifact digest. Record the authoritative gate policy in force. A change that weakens this policy needs a separately visible review under the project's approval rules.

1. Derive the set of required checks from that policy, the candidate diff, and affected dependency paths. Expand matrix entries for supported platforms or rollout combinations where required. Name any checks that legitimately do not apply and the rule that excludes them. Derive the expected set independently of the list of jobs that happened to start.

2. Match each required check to a result from an authorized producer for this candidate and relevant environment. Inspect status, selected targets, completion and evidence. Interpret the verifier's answer for each obligation. A solver can exit successfully while reporting a satisfying example of the very behavior the gate must forbid. A timeout, unknown answer or selection of zero required obligations leaves the claim open. Verify reused artifacts or cached results cover the same declared inputs and toolchain.

3. Evaluate the combined candidate. A skipped, cancelled, missing, stale or inconclusive required result blocks a passing verdict. Recompute affected requirements and evidence after a rebase, dependency or configuration change. Also reconsider the old and new writer paths on the combined tree. A change to the protected plan invalidates an earlier acceptance even on unchanged code. Bind the decision to the current subject, stage, plan and required checks at the point where it can still prevent the action. If the merge queue makes a new tree, evaluate that tree. Keep approval exceptions visible with their scope and source.

If several passing checks could still permit a broken outcome, use `compose-guarantees` to define the joint obligation. For enrolled contracts, require the typed evidence on the current plan.

A fleet can share a proof run or other reproducible check if the trusted runner establishes the complete set of inputs, including the checker, oracle, toolchain and configuration. Keep its observed result separate from permission to merge. Missing trust, inputs or observation gives an unresolved result. Avoid a queue in which routine checks wait behind long model searches by scheduling those jobs separately when this matters.

Exercise the decision logic with saved CI records or a disposable fixture. A complete set of valid results for the candidate should pass. Remove a required matrix row, substitute a green result from one agent's branch, or return a skipped verifier job and confirm each blocks promotion. If implementing the gate, use the project's existing CI entry points and surface stale or missing evidence by check name. Inspect the merge or promotion settings to confirm a failing gate really prevents the transition. If enforcement is unconfigured or inaccessible, report the verdict as advisory.

Deliver a verdict, candidate identity, policy revision, expected checks, matched evidence and specific blockers. A pass means the required checks succeeded for those inputs. Report each formal claim at its actual proof scope. The gate alone does not establish correctness of every behavior or authorize deployment.

When using [signed observations](../compose-guarantees/references/systems.md), pin the active run and attempt independently. Reuse only explicitly deterministic observations under their exact input key. Always recompute the decision for the combined subject.
