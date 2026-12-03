---
name: gate-integration
description: Determine whether the exact combined change has fresh, passing evidence for every required integration check. Use before merging parallel changes, promoting a release candidate, or repairing a gate that can pass with missing checks.
---

# Gate integration

Identify the candidate that would actually merge or ship. Capture its combined commit or tree, base, build configuration and, for a built release, artifact digest. Record the authoritative gate policy in force. A change that weakens this policy needs a separately visible review under the project's approval rules.

1. Derive the set of required checks from that policy, the candidate diff, and affected dependency paths. Expand matrix entries for supported platforms or rollout combinations where required. Name any checks that legitimately do not apply and the rule that excludes them. Derive the expected set independently of the list of jobs that happened to start.

2. Match each required check to a result from an authorized producer for this candidate and relevant environment. Inspect status, selected targets, completion and evidence. Interpret the verifier's answer for each obligation. A solver can exit successfully while reporting a satisfying example of the very behavior the gate must forbid. A timeout, unknown answer or selection of zero required obligations leaves the claim open. Verify reused artifacts or cached results cover the same declared inputs and toolchain.

3. Evaluate the combined candidate. A skipped, cancelled, missing, stale or inconclusive required result blocks a passing verdict. Recompute affected requirements and evidence after a rebase, dependency or configuration change. If the merge queue makes a new tree, evaluate that tree. Keep approval exceptions visible with their scope and source.

Exercise the decision logic with saved CI records or a disposable fixture. A complete set of valid results for the candidate should pass. Remove a required matrix row, substitute a green result from one agent's branch, or return a skipped verifier job and confirm each blocks promotion. If implementing the gate, use the project's existing CI entry points and surface stale or missing evidence by check name. Inspect the merge or promotion settings to confirm a failing gate really prevents the transition. If enforcement is unconfigured or inaccessible, report the verdict as advisory.

Deliver a verdict, candidate identity, policy revision, expected checks, matched evidence and specific blockers. A pass means the required checks succeeded for those inputs. Report each formal claim at its actual proof scope. The gate alone does not establish correctness of every behavior or authorize deployment.
