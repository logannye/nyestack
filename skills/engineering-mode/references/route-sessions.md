# Resume a route across workers and revisions

Use a session when decisions span workers, interruptions or changes of evidence. Keep a clear one-step task on its direct guide. The [planner](decision-routing.md) remains available for a single read. A session runs when the controller calls it. There is no background process.

## Resume one agent's work

Use a private controller directory outside the checkout. The example assumes a trusted project policy at `.nyestack/skill-policy.json`, a clean Git checkout and a global installation. For a dirty tree or external inputs use a digest of a frozen input manifest covering the actual task. Use separate scopes when one guide reviews multiple independent subjects.

```sh
session="$HOME/.agents/skills/engineering-mode/scripts/session.py"
private=$(mktemp -d)
db="$private/review.db"
printf '%s\n' "Verify the cached estimate before assessing the paper claim." > "$private/task"
printf '%s\n' "snapshot-1" > "$private/source"
subject=$(git rev-parse 'HEAD^{tree}')
python3 -IB "$session" start --db "$db" --owner lead --stage work --subject "$subject" \
  --task "$private/task" --policy "$PWD/.nyestack/skill-policy.json" \
  --require verify-incremental-computation --require audit-paper-claims \
  --support audit-paper-claims=verify-incremental-computation \
  --watch "verify-incremental-computation=$private/source" > "$private/start.json"
token=$(python3 -IB -c 'import json,sys; print(json.load(sys.stdin)["token"])' < "$private/start.json")
python3 -IB "$session" checkpoint --db "$db" --expect "$token" \
  --skill verify-incremental-computation --next "Compare cached rows with an independent rebuild."
python3 -IB "$session" status --db "$db"
```

Read `issues` first. Check the current subject and stage independently. On a change use `refresh` with the current subject and any new requirements. Review `ready`, `waiting`, `next_checks` and `checkpoints`. A checkpoint is only an unfinished note. It cannot satisfy a review, override a failed verdict or grant rights. Keep sensitive information out of notes and paths. No effect is retried on resume. Reconcile uncertain operations at their destination first.

- Repeat `--support CONSUMER=PROVIDER` at start or refresh for each real dependency. Both decisions must be active. Cycles are rejected. The provider must pass before the consumer. Reopening a premise also reopens its downstream decisions.
- Repeat `--watch SKILL=FILE` for relevant local files. Use regular files on trusted storage. The session hashes bytes when checkpointing, assigning and observing a local review. It checks those pins on resume and handoff. Replace the example snapshot with an actual source manifest or immutable input. The controller cannot establish a manifest's completeness, continuous stability or the provenance of a review. Keep inputs frozen through observation and acceptance.
- To exercise drift, change the synthetic source with `printf '%s\n' "snapshot-2" > "$private/source"` and rerun status. Expect `inputs_unchanged` to be false and the old next step to be withheld. A changed reviewed input blocks handoff. Read the new token, then use `reopen --skill NAME --reason TEXT` for the stale provider and repeat affected reviews. A new plan retires prior progress notes. Reopening also clears the displayed notes. History retains earlier entries.
- A single agent can collect evidence from an independent checker. Its own assertion cannot substitute for independent review or a required delivery receipt. Leave that decision open until the actual observer is available.

Sessions using support or watched inputs write version 2 plans. Updated readers accept version 1. Older readers reject version 2 and cannot interpret checkpoint events. Upgrade readers first. For rollback preserve the original database and matching tools, reconcile outstanding effects and start a fresh scope. Never translate a progress note or an older review without its inputs into a pass.

## Start from a known subject

One integration owner controls a private local directory outside worker access. Keep the database, frozen assignments, policy, independent observations and receipts there. Use one session per scope. If two independent components each need their own review of the same decision, give them separate sessions and check their combined behavior at integration.

From a trusted checkout, prepare a directory with the controller's task and protected policy. For this example the controller has confirmed a historical prediction and the reuse of derived features.

```sh
session="$HOME/.agents/skills/engineering-mode/scripts/session.py"
subject=$(git rev-parse 'HEAD^{tree}')
python3 -IB "$session" start --db "$private/route.db" --owner lead \
  --stage work --subject "$subject" --task "$private/task.txt" \
  --policy "$private/policy.json" --fact historical-prediction --fact derived-claim
python3 -IB "$session" status --db "$private/route.db"
```

Use the actual full Git tree ID or a SHA-256 of the controlled inputs. For a changed candidate recompute it. Supply planned writes with repeated `--path`, additional specialist obligations with `--require`, and observations for search only with `--signal`. The optional `--requirements` must come from the trusted controller's current `skill_gate.py requirements` run. A shape check cannot authenticate it.

Each command returns JSON. Read `issues` first. Check `inspect` and `questions` against the actual work. Use `refresh` with confirmed facts or explicit requirements. `ready` lists open decisions whose predecessors passed. `waiting` names outstanding prerequisites. `roster` shows the last recorded state. `pending` keeps stale work open even if an earlier review passed.

Save the returned `token` with the controller's latest checkpoint. Every write after creation and each handoff requires that token as `--expect`. A stale writer must reread status and reconcile its intended operation. Do not automatically repeat an operation with a fresh token.

## Delegate one decision

In the example, check the prediction cutoff before validating reuse. Give the worker a narrow task, scope, budget, stop condition and expected evidence. Keep the controller's overall task separate. Include each planned write of the slice with `--path`. Group only decisions with no pending ordering constraints.

```sh
python3 -IB "$session" assign --db "$private/route.db" --expect "$token" \
  --worker cutoff-review --task "$private/cutoff.txt" --skill audit-data-exposure
```

Save the returned `assignment` and new token. Pass the returned `dispatch_args` list as individual arguments after `skill_gate.py --policy POLICY dispatch`. Append `--delivery-log NEW_RECEIPT --result-repo CHECKOUT --` and the authorized worker command consuming its packet on standard input. Never evaluate output as a shell command. Use a separate result checkout and receipt per attempt. The worker must apply the supplied guides before making the decision.

After successful dispatch, independently read the resulting Git tree. Have a separate reviewer check the work, including any changes beyond the planned scope. Retain a fresh artifact identifying the assignment, subject, check and observed outcome. For example, the observer can recompute the eligibility of every feature at the prediction cutoff.

```sh
python3 -IB "$session" record --db "$private/route.db" --expect "$token" \
  --assignment "$assignment" --delivery-log "$private/cutoff.receipt" \
  --result-tree "$result_tree" --reviewer verifier --verdict pass \
  --evidence "$private/cutoff-observation.json"
```

The controller checks assignment, normalized task, delivered guide hashes, result tree, distinct reviewer label and evidence identity. It cannot establish the reviewer's identity, independence, actual guide use or correctness of the observation. Verify these independently. Never substitute a receipt for a result. For local work without a worker use `observe --skill NAME --reviewer NAME --verdict pass --evidence FILE` with the same database and token. A policy requiring delivery disables this shortcut. Use `fail` to preserve a negative review. Absent evidence keeps the decision pending.

## Recover and hand off

| Observation | Controller action |
|---|---|
| Lost reply or interrupted controller | Inspect `status` and `history`. Match the operation to its assignment and read the actual destination and controller receipt before any resend. `attempts` recovers arguments for outstanding grants. A grant alone cannot tell whether the runner started. |
| Failed check, lost worker or changed premise | Use `reopen --skill NAME --reason TEXT` with the latest token. This revokes the whole assignment and recursively reopens ordered dependents and confirmed companions. Unrelated work survives. Reconcile external effects before reassigning. Superseded attempts cannot report into a replacement. |
| New task fact, failed assumption, changed files or new stage | Use `refresh --reason TEXT` with changed inputs. The controller rereads recorded paths, unions obligations and compares the plan, subject, stage, input bytes and tools. Identical plans retain reviews. Material changes reopen the full roster. For a removed obligation or corrected fact start a fresh scope after reconciling the old one. Preserve its history. |
| Integration, artifact qualification or live exposure | Refresh with the current `--subject`, new `--stage` and fresh protected requirements. The stages `integration`, `release` and `rollout` add their own decision. These stages require delegated receipts on the exact combined tree. Use a manifest including build and environment inputs for non-Git local reviews. |
| All decisions reviewed | Run `handoff --db DB --expect TOKEN --subject CURRENT --stage STAGE`. Verify the scope, current evidence, assignments and combined result. Pass the returned `gate_args` alongside the trusted task and paths to the existing gate. Recompute protected obligations on the actual combined candidate. |

Handoff is advisory. It grants no permission to merge, publish, deploy or retry an external effect. The session does not revoke running processes or external credentials. Keep the real acceptance and publication checks at their respective boundaries.

The append-only SQLite history uses a local transaction for each write and a digest over the previous token and event. Keep the database and its rollback journal together on a local filesystem with reliable locking. Never let workers edit the database, its directory or the referenced files. History contains identity labels, local paths, reasons, hashes and routing metadata. Keep secrets out of those fields. After interrupted initialization inspect the path before creating a fresh session. Deliberate replacement, restoration of a complete older copy and device failure require independent recovery controls. Check against the last externally retained token.

## Require signed review at a local destination

The controller keeps the database, task, receipt directory, verification context and reviewer policy outside the worker's write access. Version 3 plans require a separate Ed25519 reviewer with custody of its signing key. An observed signature binds the reviewer's assertion. The controller must still establish reviewer independence, input provenance and the adequacy of the reviewed check.

1. Determine the required guides with the planner and gate. Create a private JSON authority with exactly `version` 1, `target`, positive integer `generation`, `reviewer` (a lowercase identifier), `key` (the base64 field of an Ed25519 public key), `expires` (exclusive Unix time in seconds) and `claims`. For every required guide including the integration decision, the corresponding claim must contain exactly `claim_sha256` from a separately approved statement and `output`, the literal path of a regular committed result. Group at most 256 decisions. Preserve the raw authority bytes.
2. Put `"handoff":{"authority_sha256":"…","operation":"request-01"}` in the gate's protected context. Match target and generation. Choose a fresh operation ID per intended use. Compute the actual gate plan. Add `--authority FILE --gate-plan PLAN_SHA256` to session start or refresh. Select stage integration for merge, release for release, or rollout for rollout. Use the exact combined tree. A work-stage proposal cannot publish.
3. Use assign and dispatch as above. The exclusive lease defaults to 3,600 seconds. Set `--ttl` from 1 to 86,400 seconds if needed. The authority expiry still applies. Run `session.py challenge` with the same arguments as record plus `--result-repo CHECKOUT`. Save the exact stdout including its newline. Verify the actual output, its claimed meaning, observations and assumptions before signing.
4. Have the independent reviewer sign with `ssh-keygen -Y sign -f REVIEWER_KEY -n nyestack-review-v1 CHALLENGE`. Run `record` with the same arguments and `--signature CHALLENGE.sig`. A receipt, copied observation or signature on another assignment cannot stand in for a new result. Missing, stale and negative results remain visible.
5. Run the [verification gate](verification-gate.md) with the ordinary protected plan and evidence plus `--session DB --expect-session TOKEN`. The result includes a publication entry only after a committed decision. Read back its position and operation with `session.py history --db DB` after an interruption. Reuse the evidence only through a fresh decision for a different task.

The local append and comparison with the latest session token share one SQLite transaction. The controller rechecks plan, authority, leases, evidence, outputs, signatures and configuration at this boundary. Serialize external configuration changes with the same controller. A complete rollback of the database requires an independent last-known tip. For a remote write, independently enforce current authority and operation identity at that destination. See the [SQLite transaction semantics](https://www.sqlite.org/lang_transaction.html) and [OpenSSH signature commands](https://man.openbsd.org/ssh-keygen).
