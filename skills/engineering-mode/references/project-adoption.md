# Adopt checks at a consuming project

Start with a clean release in a location the contributor cannot change. A controller owns a private [evidence store](knowledge.md), policy, Git mirror, approved plans, approval digests, trusted clock and latest history token. Run commands below as that controller. A worker may submit artifacts and request a review. Keep the registry, the authority to operate it and the independent observation environment outside that worker's reach.

## See what is covered

Set `s` to the absolute path of the approved installation's `engineering-mode/scripts`. Run these commands from the root of a consuming project, using the last reviewed base commit and the combined candidate as full IDs. Preview and compare before applying instructions at the chosen scope.

```sh
python3 -IB "$s/adopt.py" preview --root .
python3 -IB "$s/outputs.py" inventory
python3 -IB "$s/adopt.py" project inspect --root . --base "$BASE" --candidate "$CANDIDATE"
```

`apply --root .` installs shared instructions and an import for the second client. `check --root .` reports drift. Use `--personal --codex-only` for just that personal client. A managed instruction is a request for behavior. Confirm the effective rule in a fresh client and observe the actual decision before expanding delegation.

The inventory compares every Git path, mode, object and removal between two commits. Inspect flags for interfaces, imports, entry points, possible writes, figures, notebooks and exported claims. A static flag is a review lead. Python parsing can fail, dynamic calls can escape discovery, and a figure may carry multiple claims. Register all material outputs and the unchanged dependents they affect. Each enrolled path must be present and rechecked. Unregistered changes, deletions, symlinks, submodules and unbounded inputs stay open. Approve removals through the project's separate retirement process. Review effects outside Git, ignored files, generated runtime data, the inherited base and other writers separately. Only immutable Git bytes reach this registry.

## Plan a destination

For an output consuming an Epistemic Engine proof, use the [version 2 project protocol](engine-use.md). It pins an exact selection and a checked Lean application. A destination upgraded to version 2 keeps those requirements across retirement.

Use `outputs.py propose` to draft each binding after admission. Have the consumer check every question and corresponding artifact. Keep the approved plan, file of evidence IDs and their SHA-256 values outside the candidate. A version 1 plan contains precisely the following fields.

| Field | Decision |
| --- | --- |
| `project`, `policy` | The enrolled project name and policy ID returned by `knowledge.py status` |
| `destination`, `generation` | A local name such as `internal` and a positive, strictly increasing generation |
| `base`, `candidate` | Full Git commit IDs. Candidate must descend from base and equal the controller's checked-out HEAD. |
| `version`, `mode`, `priority` | Integer 1, one of the modes below and either `ordinary` or `urgent` |
| `outputs` | A JSON object mapping 1–256 repository-relative paths to the [exact output bindings](knowledge.md#bind-an-output-to-a-consumer) |

The selection is a separate JSON object mapping exactly those same paths to evidence IDs. A different proof may satisfy the same binding if it proves the same independently specified goal, replays successfully and matches the actual bytes. A code review can establish a signed judgment only. For a reviewed path require the exact signature decision `approve-for-stated-purpose` and match its purpose to the destination. Retain dissent, limitations and expiry. Require a stronger contract whenever a judgment would be insufficient.

| Mode | Strongest outcome |
| --- | --- |
| `advisory` | Identify dependencies, tools, key fingerprints, paths and gaps. No approval. |
| `shadow` | Replay the selection, compare the incumbent decision and record disagreements outside the registry. No effect. |
| `enforced` | Only explicit activation followed by a current assignment can register the scoped bytes. A read must revalidate them. |

A preview reports instruction drift, missing capabilities, policy, tools and destination status separately. A missing or unknown external protected job remains unobserved. No mode sets a trust root, changes host permissions, merges a branch or protects independent writers. Keep those actions supervised unless their own authority enforces the checks.

## Register and read

Use Bash arrays to keep the same inputs across these commands. Supply the independent current tip for every call. Set `TIP` to the confirmed new token after each accepted mutation. For formal replay append the matching tool paths and execution mode. Use isolation for contributions. Never run untrusted elaboration on the controller.

```bash
project=(python3 -IB "$s/adopt.py" project)
subject=(--store "$STORE" --root . --plan "$PLAN" --expect-plan "$PLAN_SHA256")
selection=(--selection "$SELECTION" --expect-selection "$SELECTION_SHA256")
"${project[@]}" preview "${subject[@]}" --expect "$TIP"
"${project[@]}" check "${subject[@]}" "${selection[@]}" --expect "$TIP"
```

`preview` exits 1 with reported coverage problems. Repair them and rerun. Invalid inputs and refused writes exit 2. Review shadow disagreements and approve a new plan with mode `enforced` before activating it. Capture `active` and `lease` from the controller's replies. Keep worker identity and attempt names distinct from authorization to invoke the controller.

```bash
"${project[@]}" activate "${subject[@]}" --expect "$TIP"
worker=(--active "$ACTIVE" --worker "$WORKER" --attempt "$ATTEMPT")
"${project[@]}" assign "${subject[@]}" "${worker[@]}" --expect "$TIP" --expires "$EXPIRY"
"${project[@]}" publish "${subject[@]}" "${worker[@]}" "${selection[@]}" \
  --expect "$TIP" --lease "$LEASE" --operation "$OPERATION"
"${project[@]}" read "${subject[@]}" --expect "$TIP" --active "$ACTIVE" --operation "$OPERATION"
```

The local publication is a single committed history event binding all paths to existing immutable objects. Read returns the rehashed bytes in `data_base64` with their exact claims, observations and limits. The result is for the approved purpose at that tip. Recheck before another effect. Interpreting, executing or sending those bytes requires its own authorization. The Lean publication theorem checks the normalized grant rule. Its executable comparison covers 384 finite combinations. Parsing, subject identity, clock, SQLite, operating system isolation and observer honesty are separate assumptions.

## Recover without reviving authority

* On interruption run `adopt.py project status --store "$STORE"`. Reconcile the operation and observed tip against independently retained records. A historical publication alone cannot supply current bytes. Never resend an uncertain operation under a new name.
* `assign` with a fresh attempt replaces the prior grant. A worker lease lasts at most a day. A later controller can reconsider delayed evidence by rechecking it under the new grant. The local ceiling is eight live assignments with two slots reserved for urgent plans. Deferred work remains unassigned. This is a scheduling limit with no throughput claim.
* `retire --store "$STORE" --expect "$TIP" --destination "$NAME" --active "$ACTIVE" --reason "$WHY"` closes a destination. Reconfiguring policy retires all current plans. Approve a newer generation even to restore a prior configuration. A withdrawal reopens affected reads and reports historical operations through `knowledge.py impact`.
* Keep an independent latest tip and snapshot digest. Follow [backup and recovery](knowledge.md#operate-and-recover-the-controller) in a new private directory. Never run the recovered and original copy as competing authorities. Compare committed operations and read back bytes before resuming work. A restored old snapshot cannot detect its own rollback.
* A v1 reader can retain older evidence with an outdated checker and hold its use. Readmit the exact original objects with the new verifier and a fresh run. An old reader encountering an unknown event must stop. Preserve its input, restore a compatible reader and replay. Never edit history to get an older reader to accept a newer record.

In the source checkout run `python3 -IB tests/test_downstream.py` against an isolated external Git project. It exercises permitted and wrong outputs, restore, lost replies, live policy replacement and stale workers. Add `--skills` with the installed skills directory to check a real installation.
