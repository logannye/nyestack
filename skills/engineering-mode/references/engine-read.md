# Read a formal answer from the Epistemic Engine

Use this receiver when a task needs one specific proof at an independently chosen checkpoint. It reads immutable local files. A successful read returns `checked-at-cut` and `authority: none`. The caller still owns the request, interpretation, enrollment and any decision to use the result. There is no write to the Engine, evidence store, Atlas or installation.

A proof of a statement in a formal model stays within that model. Observations, experiments, search outcomes, rankings and costs cannot establish a premise. A negative answer needs a proof of the negation. Missing evidence leaves the question open.

A project with separate authorization can [consume a journal answer](engine-use.md) through a checked Lean continuation. The reader itself never registers the output.

## Try a correction

From a trusted source checkout with Python 3.10 or newer, Elan and the pinned Lean toolchain installed, run the public arithmetic example. It checks a repeated premise, two proofs of one claim, a withdrawal, a new application and a refutation. It also challenges the receiver with an invalid proof and a coherent journal.

```sh
reader=skills/engineering-mode/scripts/engine_read.py
lean="$(ELAN_TOOLCHAIN=leanprover/lean4:v4.29.1 elan which lean)"
python3 -IB "$reader" describe --lean "$lean"
demo="$(mktemp -d)/example"
python3 -IB tests/check_engine_read.py --lean "$lean" --example "$demo"
```

Only the example creates a directory of demonstration inputs. For this public exercise the fixture author controls both sides. Replay the example using its printed policy digest.

```sh
pin="$(python3 -IB "$reader" describe --policy "$demo/policy.json" |
  python3 -Ic 'import json,sys; print(json.load(sys.stdin)["policy"])')"
python3 -IB "$reader" read --lean "$lean" --pin "$pin" \
  --policy "$demo/policy.json" --intent "$demo/intent.json" \
  --snapshot "$demo/snapshot" --trusted "$demo/reviewed"
```

For real work, obtain the pin from the recipient's current authority **before** opening the proposal. Computing it from submitted bytes would let the proposal authorize itself. Keep the run, export, approved code, receipt and private diagnostics local.

## Check the actual provider

Run the trusted reader with `describe --skills "$HOME/.agents/skills"` or `describe --skills "$HOME/.claude/skills"`. It inspects the chosen package as data, resolves a client link at the package boundary and compares the controller resources to the trusted index. It reports the index digest, location digest, relevant assets, supported codecs, toolchain commits, limits and missing or changed components. Optional `--lean`, `--trusted` and `--policy` report local digests without running the supplied verifier. An older installation can remain useful for its existing work. An unavailable, unknown or incomplete installation cannot perform this read.

Use a trusted controller and distribution in a protected, stable environment. Run the actual command from the selected installation. Have the caller record the description and current policy with each attempt. The tools assume local POSIX files, physical input paths and private temporary storage outside the source directories. A read has no network or project action to retry. Until a new read succeeds, keep the use open.

## Prepare the request independently

The receiver selects three inputs. No file in the export selects an executable, destination, code search path or permission.

* **Policy.** A receiver-owned JSON file. Supply its exact byte SHA-256 as `--pin`. Use schema `nyestack.engine-read/1`, one `codec`, and exactly the fields below. Unknown and duplicate fields are refused in the contract records.
* **Intent.** An independently chosen request in a separate JSON file. The policy commits to its exact bytes. Give identical questions distinct external IDs when they belong to different tasks.
* **Trusted inputs.** An independently reviewed local directory containing either approved Lean material or a qualified native file checker. Lean sources, compiled imports and tools are executable trusted inputs. Review their code, imports, toolchain and interpretation before enrollment. Never grant execution to a proposed digest by copying it out of a journal.

| Policy field | Required meaning |
|---|---|
| `schema`, `codec` | The exact versions above and below |
| `provider`, `engine` | Capability index digest and independently enrolled Engine release or source manifest digest |
| `run`, `consumer`, `purpose` | Digests identifying the run, receiving project or task and specific permitted use |
| `head`, `acquisition` | Complete selected operation head and exact acquisition packet digest for the chosen codec |
| `epoch`, `allow` | Current authorization generation as an integer from 0 through 2⁶³−1 and the Boolean `true` |
| `intent`, `environment` | Intent file digest and the exact verifier configuration for the codec |

Use lowercase hexadecimal SHA-256 digests throughout. A file digest covers the original bytes including the final newline when present. A value digest is SHA-256 of UTF-8 bytes from Python's `json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))` with ASCII escaping enabled. No floating-point inputs are accepted. Digests identify data under the receiver's integrity assumptions. They do not authenticate the issuer.

### Lean application journals

Choose `lean-journal/1`. The snapshot contains the original `packet.json` and `journal`. The packet supplies the arm, budget and ordered waves, with a pinned prefix for a restart. The acquisition digest covers the packet bytes. The journal is canonical JSON Lines, one `[head,event]` pair per terminated line. Start with 64 zeroes. Each head is the value digest of `[previousHead,event]`. Select an export ending at a completed observation point or the cold verification. The policy names that final head, including any calls and refusals in the prefix.

The intent contains exactly the following fields.

| Field | Meaning |
|---|---|
| `external` | Receiver-assigned external task digest |
| `request` | Value digest of `[wave,question]`. A retained restart question uses `["kept",prior,index,question]` with the committed prefix digest and zero-based position. This is a new acquisition. |
| `question` | Value digest of the unsigned question in the request |
| `goal` | SHA-256 of the exact UTF-8 text of the unsigned Lean proposition, without a trailing newline |
| `yes` | Boolean selecting the proposition or its negation |
| `version`, `origin`, `needs` | Selected version, original derivation and the ordered array of premise versions, including duplicates. Names have the form `v0`, `v1`, … |

The environment contains `tools` with exact `lean` and `leanchecker` binary digests, `proof` with the digest of the reviewed `Proof.lean`, and `imports` mapping each approved simple module name to its compiled `.olean` digest. Supply those files under `--trusted` and the absolute Lean binary path under `--lean`. Use the entire corresponding trusted distribution and matching library build. Rebuild imports from pinned sources at enrollment. Different toolchain profiles require new pins.

`Proof.lean` is the receiver-approved Round module for this cut. It contains the original preamble, `namespace Round`, one `theorem vN : type := term` per row in order, any immediate existential introduction `qvN`, the ordered `#print axioms` lines and `end Round`. Only the supported rendering is recognized. Each batch must reproduce the committed source, zero-axiom transcript and byte count. Search replies carry no support. The reader checks earlier live premises, origin withdrawal, exact restoration types, requests, answers and full live sets. It compares the ordered version references in the approved source. This conservative syntactic rule may reject alternative proof renderings.

The adapter constructs a private Lean application from the approved module and numeric indices. Lean checks the order of issuances, withdrawals and restorations, recomputes the final support list and checks the selected scope and signed type. The sibling kernel checker replays each module. The public response includes the goal digest, polarity, derivation digest and application digest. To compose, reproduce the typed application in the same interpretation. The receipt alone cannot inhabit a proposition.

### Version-one proof frames

Choose `proof-files/1` for file-sized frames or `proof-bytes/1` for the original one-byte record bounds. The snapshot supplies four regular files named `request`, `fragment`, `history` and `acquisition`. The policy head binds the **complete observed history bytes**, including declined operations. The acquisition digest binds the separate issuer record as opaque provenance. Its authenticity and relationship to the history belong to the recipient. Neither a database nor a projected list of successful events substitutes for the history.

The intent contains `external`, `request` and `fragment` digests plus `library` (1), `generation` and `slot` as nonnegative integers. The environment contains `sources` and `file_client`. Use the manifest digest and a qualified executable digest listed by `describe`. Supply the exact reviewed executable as `--trusted` directory member `FileClient`. It implements the existing `Exchange.run` decision over the cold history. This profile currently qualifies the macOS arm64 build. Other builds need a separate check and protected enrollment. The proof-byte limit includes request, fragment and answer together at width one. The larger file path never relaxes the byte profile.

A success binds the object-calculus answer by digest and length. A host Lean interpretation requires its own checked transport. The reader does not publish a new record, reserve a slot or write a receipt into the snapshot.

## Understand the guarantee

The [formal core](EngineRead.lean) proves equivalence of the executable support test and finite derivability over strictly earlier versions, monotonic loss under withdrawal, exclusion of dependent versions, conditional interpretation, exact eligibility and premise order, typed attachment and consumption. The reference, type, term and context enter together through the chosen theory, closed Lean goal and exact proof. Open obligations require explicit abstraction. Application requires a checked term at the receiving endpoint.

The [journal laws](EngineTrace.lean) characterize which decoded histories can reach a state from the empty book. A restored application must have a fresh version, an unrevoked original with no live representative, live inputs and the same rule, sign, claim, result type and ordered premise types. The application theorem combines that history with eligibility and the signed proposition. The cold replay checks the complete selected cut even when the latest proof depends on only a few rows.

The proof starts at typed values. Python decoding and projection, cryptographic commitments, authority, storage, the trusted runtime, approved provider code and correspondence between an external question and its formalization remain explicit assumptions. The command rechecks the selected files after verification. It provides no global latest-head lookup, atomic read across changing writers, revocation oracle or reusable access token. A different head, grant, environment, intent or correction requires a fresh read. There is no automatic substitution of an alternative proof.

On refusal the command exits with status 2 and a bounded diagnostic on standard error. Keep the original data and locate the named field or event. Reconstruct the approved export and replay it. A refusal says nothing about whether the requested proposition is false.
