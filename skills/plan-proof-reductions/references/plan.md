# Resume a proof plan

Start with a statement and one next step. A small proof needs no queue or service. For alternatives, shared results or a resumable investigation, use the following commands from the `plan-proof-reductions` directory with Python 3.10 or later.

```sh
python3 -IB scripts/plan.py examples/ramsey.json
python3 -IB scripts/plan.py examples/ramsey.json --records examples/reviewed.json
python3 -IB scripts/plan.py examples/ramsey.json --lanes 3
```

The first call returns three jobs. Pick `lower` and `fan`. Check the witness on every smaller order and prove the upper bound on six vertices. In the [sample return](../examples/reviewed.json), both use the same [Lean file](../../lift-computational-certificates/references/Ramsey33.lean), declarations `lower` and `upper`. The file digest doubles as the context for this miniature example. These are demonstration records. A real investigation must also pin the environment, definitions and intended claim.

The second call returns just `threshold`. Check that both arguments concern the same colorings. Use `ramsey33` and the expanded `target` for this step. Try changing one digit in a ticket in a **copy** of the records. The planner refuses the stale record and emits no jobs. The third call partitions the original three jobs across lanes 0, 1 and 2.

## One owner for a snapshot

1. Keep an immutable copy of the [plan](../examples/ramsey.json), reviewed returns and referenced artifacts. Use a protected SHA-256 of a manifest containing the target, parameters, allowed hypotheses, definitions, libraries and toolchain as `context`. Confirm the skill exists in this release. The planner checks names syntactically and never opens worker-supplied paths.
2. With one agent, take one job at a time. With multiple workers, use [coordination](../../coordinate-workers/SKILL.md) and [composition](../../compose-guarantees/SKILL.md). One controller freezes each wave, allocates budgets and grants each chosen ticket once. Give each attempt its own output location. Share read-only premises. Use the [routing session](../../engineering-mode/references/route-sessions.md) for applicable guide assignments. Keep dispatch, leases, retries and cancellation in the existing controller.
3. A lane is the zero-based position of the node in sorted **all** node IDs modulo the lane count. It stays stable across partial returns on the same plan and lane count. Lanes may be empty. Keep the plan digest, records digest, lane count and active grants with the wave. A ticket identifies mathematical inputs. It grants no ownership. Drain or revoke old grants before repartitioning. Recomputing a snapshot alone cannot prevent two controllers issuing the same job.
4. Verify each return against its grant and the artifact bytes. Check scope, assumptions and remaining gaps. Record a usable argument as `candidate`, or a failed route with its diagnostic as `blocked`. A timeout may be retried by the controller without closing the route. Archive superseded returns separately. Publish the next complete record set atomically under one writer, then recompute. Keep unselected or late evidence in history. A blocked route says nothing about the truth of the target.
5. `work` lists ready jobs. `stalled` means no route remains available under these records. `review` means the root has a candidate. Independently check the original claim, merged proof and dependencies using the [mathematics guide](../../engineering-mode/references/mathematics.md). No state certifies a proof.

## Format and rejection rules

- Each input is UTF-8 JSON up to 16 MiB with unique keys. The plan has exactly `version` (integer 1), `target`, `context` and `nodes`. IDs and skill names match `[a-z][a-z0-9-]{0,63}`. Digest fields are 64 lowercase hexadecimal digits. Use 1–10,000 nodes, at most 100,000 premise references and 1–10,000 lanes. The default is one lane.
- A node has `statement` (1–4,096 characters with substantive text), `skill` and `via`. A leaf has `[]`. For example, `[["a","b"],["c"]]` requires both a and b, or c alone. No inner list can be empty. Every node must be reachable and the graph must be acyclic. Package induction with its measure and base cases inside a lemma.
- The records file is an array of up to 100,000 rows. Copy `node`, `using` (sorted) and `ticket` from the job. Add only `disposition` and `evidence` (artifact SHA-256). Supply every prerequisite record used, even after resuming. Select at most one candidate per goal. Keep at most one outcome per route. A ready join takes priority over expanding further alternatives. Among ready routes the first sorted premise list wins. A blocked join releases the next option.
- The planner hashes JSON with Python `json.dumps` defaults except sorted keys and compact comma and colon separators. The ticket covers version, context, target ID, node ID, statement, skill and a mapping from selected premise IDs to their reviewed row digests. Changing a consumed result invalidates every dependent ticket. Changes to unrelated alternatives can preserve reusable work. Compare the whole `plan_sha256` separately before dispatch.
- Success returns one JSON object. Invalid input exits 2 with a diagnostic on standard error. For stale or conflicting records, compare the source artifacts, archive affected rows and their consumers, and reissue from the last verified inputs. The tool has no persistent state and makes no changes to the inputs.

## Resolve the project evidence

For an enrolled plan add `--store DIRECTORY --expect-policy POLICY_ID`. The [evidence controller](../../engineering-mode/references/knowledge.md) must supply the current policy identity. The planner now checks the exact statement, proof context, kind, dependency selection and evidence bytes. It can recover previously checked candidates without a records file. An explicit records file in this mode may only select available candidates with the same evidence IDs, routes and tickets. Unknown digests cannot release dependent work.

Review `store.open` for the smallest missing prerequisites. A different proof for a shared premise can require replaying the join. The original file-only mode remains a scheduling tool for provisional candidates and negative work notes. Neither mode grants a proof or a release. Recheck the selected route with `knowledge.py use` when a new consumer relies on it.
