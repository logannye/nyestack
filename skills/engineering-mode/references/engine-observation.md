# Recover an answer from a summary

Fix the allowed states, what a receiver can see, the question and the acceptable answers. For every visible value, one answer must work for **every** allowed state with that value. With exact readout, two indistinguishable states with different answers disprove recoverability. With several allowed actions per state, pairwise overlap alone can miss a conflict across three states.

[Observation](Observation.lean) supplies a constructive decoder, a finite choice procedure with explicit coverage, a family of counterexamples and composition across compatible domains. [WordTransport](WordTransport.lean) translates typed sequences of operations. A proof that the operations commute still needs a readout theorem. Each approximate step propagates the incoming error. Record the direction, unit, horizon and domain of the bound. Recheck after changing any of them.

The commands below check local, independently approved inputs. Neither reads the Engine's live storage. A caller must first establish the right to read the export and its correspondence to the intended formal object. For external proofs use the [Engine reader](engine-read.md) and its separate policy. A digest alone grants no permission.

## Prepare a receiver

Use a complete installation and a trusted local Lean distribution with its sibling `leanchecker`. Set `scripts` to this guide's sibling `scripts` directory and `lean` to the absolute path of the real compiler.

```sh
python3 -IB "$scripts/engine_read.py" describe --lean "$lean"
```

Require `state` equal to `available`. Pin the precise `provider` and `tools` returned on the approved installation. Accept an independently supplied lowercase SHA-256 of the **exact policy bytes** as `pin`. File hashes cover exact bytes including any trailing newline. For structured identities use `engine_io.key`, SHA-256 of sorted, compact JSON with ASCII escapes and no newline. Each context field holds a separate lowercase digest of the corresponding formal specification or identifier. Neither interface accepts omitted or extra fields. Keep each input file within 1 MiB. Numbers must be integers from 0 through 2⁶³−1. A verifier timeout or refusal leaves the decision open.

## Find a sharp lower estimate

Write the entire finite relation as 1 to 64 ordered pairs `[visible, truth]` in one JSON array. For example, `[[1,2],[0,1],[1,3],[0,0]]` represents two possible readings per visible value. The smallest valid tolerance is one. Returning zero for view zero and two for view one always underestimates or equals the truth. No single reading for view zero could be both zero and one.

The policy contains these exact fields.

| Field | Meaning |
|---|---|
| `schema` | `nyestack.observation-envelope/1` |
| `provider`, `tools` | Approved installation and tools |
| `context` | Object with `subject`, `consumer`, `purpose`, `theory`, `model`, `assumptions`, `observable`, `units` |
| `relation` | File hash of the complete finite relation |
| `direction`, `limit` | Literal `lower` and the requested maximum error |

```sh
python3 -IB "$scripts/engine_bounds.py" --relation "$relation" \
  --policy "$policy" --pin "$pin" --lean "$lean" --trusted-local
```

Read `status` even on exit zero. `possible` means the requested tolerance works. `impossible` refutes **every** deterministic decoder at that tolerance. Both include the minimum, a valid rule at that minimum, its default outside the relation and zero-based indices of two rows attaining the width. [Envelope.minimum](Envelope.lean) proves the result for every tolerance. The receiver specializes that theorem to the exact ordered list and checks the requested decision separately. It rejects additional logical axioms. Keep the inputs to regenerate the proof and compare its digest. A returned rule contains local information and inherits the relation's handling restrictions.

The list defines the formal domain. To apply it to a different system, prove coverage, the readout correspondence and any unit conversion first. Experimental samples cannot establish a universal premise.

## Resume a projection after a partial row

Use a dedicated, private, owner-controlled local directory. The only write target is its disposable `observations.sqlite` cache. No other writer may bypass this protocol. The owner pins a complete export independently of the cache.

A journal is a JSON object with `schema` equal to `nyestack.observation-checkpoint/1` and `rows` containing at most 64 ordered objects. Each has a distinct digest `id` and an `updates` array. Each of the at most 128 updates across all rows is a tuple `[key, revision, tag, value]`. Revisions are positive and identify a single payload per key. Tag one stores a value. Tag zero requires value zero and retains the revision of a deletion. Empty rows and repeated identical updates are significant parts of the history.

Use this exact policy.

| Field | Meaning |
|---|---|
| `schema`, `allow` | The journal schema and literal `true` |
| `provider`, `tools` | Approved installation and tools |
| `context` | All eight context digests above plus `run` |
| `store`, `journal` | Structured identity of the absolute physical cache path as a JSON string, and the journal file hash |
| `lease`, `epoch`, `expires` | Grant digest, positive strictly increasing generation and exclusive expiry in Unix seconds |
| `parent` | Null for initialization, otherwise the exact token returned by the preceding committed operation |
| `applied` | Number of flattened updates included in this cut, possibly stopping inside a row |

```sh
python3 -IB "$scripts/engine_checkpoint.py" apply --store "$store" \
  --policy "$policy" --pin "$pin" --journal "$journal" --lease "$lease" \
  --lean "$lean" --trusted-local
```

An authorized first application or advance returns `advance`. Repeating the same current operation returns `known`. Use `verify` with the same arguments for a fresh read of the committed state. After a lost reply, verify the selected current cut before retrying. A new cut must retain every prior row, including empty rows and the unapplied end of a row. Advance only from a freshly observed parent. A changed scope, fork, expired lease or conflicting revision requires reconciliation. Restore the exact inputs or start a separately authorized cache in a fresh private directory. Never discard a deletion to repair a mismatch.

[Retained](Retained.lean) proves pointwise resumption for arbitrary suffixes and order independence under a consistent version catalog. [CutWire](CutWire.lean) checks the normalized tuple and update guard. The receiver compares concrete Lean reductions with a cold reconstruction and rereads the SQL state before and after commit. The proof covers the model. Input authentication, the host clock, exclusion of unauthorized writers, the Python translator, SQLite isolation and filesystem durability remain explicit implementation assumptions. The cache can always be reconstructed from the original approved export. Neither cache state nor a receipt authorizes publication, equipment control or a claim about the physical world.
