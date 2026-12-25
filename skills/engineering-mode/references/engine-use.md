# Apply a checked Engine answer in a local project

A project may register a specific Git artifact whose Lean declaration consumes an answer at a particular [Engine checkpoint](engine-read.md). The project controller owns the registry, plan, current permission and evidence. The Engine stays read-only. A registry write has no authority over another store, a remote service, publication outside the project, deployment or the host's instruction files.

## Try the two tests

Run these commands at the repository root with Lean 4.37.1 available. Each test uses a disposable local Git project, a synthetic arithmetic theory and a separate controller ledger. The first admits two derivations, applies one, checks a withdrawal and a reissue, and then revokes the local selection while its alternative remains available. The second stops subprocesses around the SQLite commit, reads back the result independently and compares the registry transition with the Lean rule.

```bash
lean="$(ELAN_TOOLCHAIN=leanprover/lean4:v4.37.1 elan which lean)"
python3 -IB tests/check_engine_use.py --lean "$lean"
python3 -IB tests/check_project_fence.py --lean "$lean"
```

In the source checkout, `tests/check_engine_use.py` constructs every input. Its authority and both example endpoints are for tests only. Use individually reviewed, immutable local files. Lean elaboration can run code. Never run a candidate from an untrusted party on this controller.

## Bind the receiver first

Start with the [project registry](project-adoption.md) and the [knowledge policy](knowledge.md). Version 1 remains available for its original purposes. Version 2 adds `applications` with exactly one entry per output, from one to sixteen files. Each output is a standalone Lean source bound for `premise` or `report`. Require a local, axiom-free theorem without imported evidence or other policy premises. Keep the formal argument of the theorem explicit. Choose the signed input and independently specify what the receiver may infer.

| Form | Contract | What the recipient checks |
| --- | --- | --- |
| `exact` | A source defining `Endpoint.Input`, `Endpoint.Result` and `Endpoint.transfer` | The interpreted proposition is definitionally equal to the independently chosen input. The checked function yields the result. |
| `uniform` | A source defining `Continuation.Result` and `Continuation.transfer` | Apply a theorem defined for every proposition to the exact answer and its proof. The result remains indexed by that proposition. |

The output is the checked continuation's Git bytes. Its receipt identifies a separate, replayable application. For example, a uniform proof may establish a consequence of a negative answer. It cannot convert a proof of a negation into a positive claim. The executable [receiver](../scripts/engine_use.py) imports the exact checked module and endpoint, builds the typed application and requires an empty axiom report. It accepts only `lean-journal/1` in this version. An object proof from another calculus needs an independently checked interpretation.

1. Choose the project, policy, destination, new generation, full Git commits, output bindings, selected evidence and form. Set mode to `shadow`. Each entry in `applications` contains exactly `policy` (digest of the read policy), `evidence` (the selected local ID), `form` and `seal` (initially null). Use a provisional 64-digit policy digest for preview while constructing the actual read policy.
2. Check the `contexts` returned by `adopt.py project preview`. For an independent implementation, let `H(tag, x)` be SHA-256 over the compact, sorted, ASCII-escaped JSON encoding of `["nyestack",1,tag,x]`. Let `T` be the plan restricted to `project,destination,base,candidate,generation,policy`. For each path `p`, the consumer is `H("engine-consumer-1",[T,p,outputs[p],evidence,form])`. Purpose is `H("engine-purpose-1",outputs[p].purpose)`. Excluding the read policy, seal and preview mode from this calculation permits separate review without a circular hash.
3. Obtain the independently authorized read policy for these identities and this checkpoint. Pin its digest in the plan. Beneath `$INPUTS/<policy digest>/` provide `policy.json`, `intent.json`, `snapshot/` and `reviewed/` following the reader layout. Pin the actual plan file and exact selection externally. Provide the approved Engine Lean binary separately from the project Lean binary.
4. Run `check` in shadow mode. Inspect the ordered premises including duplicates, polarity, external request, version, origin, acquisition, code and interpretation. Approve each complete receipt explicitly. Copy the corresponding `seals[p]` into `applications[p].seal`, computed as `H("engine-application-1",applications[p])` over the **returned receipt**. Set the mode to `enforced` and independently pin the new plan. Changing the evidence calls for a fresh policy and seal even when it proves an identical statement.
5. Follow the registry's activation, assignment, publication and read commands. Supply these additional flags to each command taking a plan. Reconcile the authoritative history token after every operation. Keep the source, selection, policies and theory immutable throughout replay and commit.

```bash
receiver=(--lean "$PROJECT_LEAN" --engine-lean "$ENGINE_LEAN" --engine-inputs "$INPUTS" --trusted-local)
"${project[@]}" check "${subject[@]}" "${selection[@]}" "${receiver[@]}" --expect "$TIP"
```

## Handle interruptions and corrections

The operation name is unique across the registry. Keep the original active ID, worker, attempt, lease, destination and selection. If a reply is lost, confirm the current authoritative tip independently. Use this read-only lookup before attempting another operation.

```bash
"${project[@]}" lookup --store "$STORE" --expect "$TIP" --destination "$DESTINATION" \
  --active "$ACTIVE" --worker "$WORKER" --attempt "$ATTEMPT" --lease "$LEASE" \
  --operation "$OPERATION" "${selection[@]}"
```

| Result | Safe next step |
| --- | --- |
| `known` | Compare the recorded publication ID. Obtain a fresh `read` for use. |
| `conflict` | Stop. Restore the original request and reconcile the mismatching selection or grant. |
| `absent` | Check current authority and reconcile any competing writer before retrying this exact intent. |
| `NYE-PROJECT-01` | Use the reported path and reason. Refresh status, resolve the open premise, verify the complete inputs and repeat shadow replay. |

`status` lists historical applications and open local support. An active grant does not imply an available answer. On any new Engine cut, revoke the old generation through the same project authority before allowing use at the new cut. Retain the history. Reopen all affected consumers, including those sharing an earlier premise. `knowledge.py impact` and `withdraw` identify uses of local support. A new authoritative grant, independent selection, checked application and fresh operation are required for replacement. A retired destination retains the version 2 minimum. The receiver does not discover a new remote head or enforce revocation in an independent copy.

## Assurance boundary

[ProjectUse.lean](ProjectUse.lean) proves when a normalized request commits, that a committed application has the required authorization and proof under its assumptions, and that later steps preserve the original operation and resolve a retry without a second effect. A normalized grant includes the destination, plan generation, worker, attempt and lease. A plan fixes the policy, artifact, exact interpretation and evidence. Expiry, conflicting state and missing support close the relevant gates. The executable protocol uses lookup followed by publication only for an absent operation. A stale attempt must reconcile against the latest history.

The controller checks evidence before the write and rechecks unchanged inputs at the local transaction. The event, operation and new tip commit together. The store uses a SQLite immediate write transaction, rollback journaling and EXTRA synchronization. See [SQLite transactions](https://www.sqlite.org/lang_transaction.html), [isolation](https://www.sqlite.org/isolation.html) and [synchronous settings](https://www.sqlite.org/pragma.html#pragma_synchronous). The fault tests cover process interruptions on the tested host. They do not establish power-loss durability.

The trusted boundary includes the current policy and tip, private single-authority store, honest clock, immutable reviewed inputs, Python adapter, Lean tools and imports, digest comparisons, SQLite, filesystem and hardware. A controller that can replace history or grant itself arbitrary authority is outside the model. The Lean theorem concerns the normalized transition. The finite comparison and crash tests link that rule to this implementation. They leave full program refinement and hostile-host protection open.
