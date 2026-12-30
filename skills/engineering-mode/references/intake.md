# Lean intake

Use S for the trusted engineering-mode scripts directory. Apply the [private Atlas protocol](knowledge.md#connect-formal-work-to-the-private-research-atlas) first. Discovery is read-only and grants no admission. Retain the exact question, version, units, assumptions, authority and proposed receiving test.

~~~sh
python3 -IB "$S/intake.py" check
python3 -IB "$S/intake.py" show M17
python3 -IB "$S/intake.py" related M75 --cross-domain
python3 -IB "$S/intake.py" find --profile client --name Diagonal --conclusion Eq
python3 -IB "$S/intake.py" route recover-pair
python3 -IB "$S/intake.py" type NyeStack.Intake.Diagonal.viaMeasure --profile client
python3 -IB "$S/intake.py" module IntakeOrder --source
python3 -IB "$S/intake.py" frontier --withdraw NyeStack.Intake.recovered_eq
python3 -IB "$S/intake.py" opportunity
python3 -IB "$S/intake.py" match --observation order --witness two-arrows
python3 -IB "$S/intake.py" contract binary-recovery
python3 -IB "$S/intake.py" handoff binary-recovery --context "$CONTEXT" --resume < "$CHECKPOINT"
python3 -IB "$S/intake.py" frontier --route trace-alternatives --withdraw-module IntakeBranching
python3 -IB "$S/intake.py" model neural --source
python3 -IB "$S/intake_pool.py" projects "$POOL" "$TERM"
python3 -IB "$S/intake_pool.py" declarations "$POOL" "$PROJECT" "$TERM"
~~~

- show → original question, previous model review, residual, pinned source and related applications. A source can supply only a definition or one ingredient. Keep the scope of the previous assessment.
- find → core, optional, source and client declarations. Filter by name, structure, conclusion head, repeated --symbol or ordered --binder 0=HEAD. related compares source declarations by conclusion head, matching argument positions and existing structure tags. Treat every proposal as a lead.
- type → ordered telescope. Nonnegative integers reference earlier arguments. A large term uses nodes in order, where −1 denotes the first node, −2 the second and so on. Each node can use only earlier nodes. The final node is the root. Pass --expand for the full tree. $0 refers to the nearest local binder. Shape is a retrieval aid. Confirm the complete Lean statement in the selected profile.
- module → take the module name from type --profile client. Read the dependency order and digests under the locked compiler and Mathlib profile. Add --source for just that receiving file. Preserve notices and test a typed application before reuse.
- route → reviewed claim, limits, boundary examples and alternative witnesses. Each proof requires all its listed references. Check the full dependency graph and actual hypotheses before relying on the result.
- frontier → remove one or more named references, optionally --restore an already withdrawn name. Recompute from the immutable snapshot. A route needs a surviving witness and all controls. This simulation follows known references in receiving modules, including types. It stops at imported declarations. Replay the complete profile on changes to dependencies, versions, objects or source.
- Continue via --offset and --snapshot from the preceding page. Refuse mismatched snapshots. The commands neither fetch sources nor modify the Engine or Atlas.

## Transfer and restart

1. Select a related question with opportunity. Expand an exact pilot, question, route or revision key. Preserve original and migrated versions, notices, roles and limits. The local Lean Pool tool reads a physical checkout at the pinned revision without running its code. Select a returned project ID and inspect its source. Unknown types, imports, costs and rights stay unknown. Keep private queries local.
2. Continue a Pool result using next_offset as --offset and snapshot.token as --snapshot. Use match to intersect domain, codomain, observation, variance, units, witness, shape or question. Repeat --available for staged imports. Additional modules count the missing transitive source files. A matching label, number or type cannot justify a substitution.
3. Select contract LABEL and pass --via NAME for alternatives. Follow the actual proof term, ordered argument slots and repeated depends entries. Verify the context map, decoder and acceptance implication at the destination. A positive decoder need not preserve a refutation. Two arrows imply equality for ordered observations. Equal values alone cannot supply either arrow.
4. Bind CONTEXT to the SHA-256 of the private receiving request, locked inputs, conventions and allowed use. Start handoff without --resume. Keep only the checkpoint field for standard input on restart. Repeat --bind SLOT=TICKET:ARTIFACT_SHA256 for ready tickets in the same context. Hash the exact proposed witness. A changed input requires a new checkpoint. Even a complete list needs an independently checked application.
5. Inspect frontier --route LABEL. Use --withdraw-module and --restore-module to trace import changes, including suppliers outside proof value references. Preserve the correction history in the receiving project. Rebuild surviving alternatives and affected controls from clean inputs. Restore only after rechecking. Track unique accepted uses separately from aliases and search results.

## Reproducible verification

Read [source notices](intake/source-notices.md) and [original replay records](intake/migrations.json). Opportunity lookups expose related originals. Reconstruct each original input digest from the compiler distribution, library revisions, manifests, licenses and original module hashes. The recipe specifies the repository commit for the original hosted comparison. FormalGen’s old distribution supported a joint compilation here. Statlib’s original replay targets the exported stopping theorem. Apply port edits only after preserving those sources.

[Source lock](intake/sources.json) → [clients](intake/clients.json) → [routes](intake/routes.json). Each client is one fenced source, directly extracted and hashed. The [catalog](intake/catalog.json) maps IDs to module, source spelling, one-based line and file hash. Receipts bind those bytes and the generated telescopes. Types and definition bodies have separate SHA-256 commitments over canonical expressions. For theorems, retain source hashes, checked statements, kernel replay, axioms and references extracted from proof values. The receipt omits full proof terms. A referenced theorem can still be mathematically redundant.

Use a fresh isolated environment. The hosted checker builds the pinned external modules from source against Lean 4.37.1 and the reviewed Mathlib dependency set. Official distribution objects and the pinned Mathlib cache remain inputs. Check both independently. The hosted verifier also requires the reviewed Linux object inventory before compilation. Fresh kernel replay covers the selected rebuilt modules, every native and receiving dependency staged with them, and their joint import. The index probes upstream declarations in a separate import. A probe does not replay the entire upstream library. Allowed axioms are propext, Classical.choice and Quot.sound. No native proof shortcut, dependency installation in the core, or unrestricted external provider is implied.

Use the provider returned by check only after independently reviewing the installed revision. For offline replay, supply clean checkouts at mathlib and every provider ID in the source lock under ROOT. Prepare Mathlib’s exact package checkouts under .lake/packages and its required build objects in advance. No upstream build script for an outside pilot runs here. Use an independently approved physical directory, read-only inputs and a separate private scratch directory. Review the release digest and actual objects separately before supplying their pins.

~~~sh
python3 -IB "$S/intake_replay.py" inspect --trusted-local --pin "$PROVIDER" --lean "$LEAN" --root "$ROOT"
python3 -IB "$S/intake_replay.py" replay --trusted-local --pin "$PROVIDER" --lean "$LEAN" --root "$ROOT" --objects-pin "$OBJECTS" --scratch "$SCRATCH"
~~~

The Statlib joint-law definition and composition results are selectively adapted under a separate name with [license](intake/Apache-2.0.txt) and notices in the source. This avoids colliding with PFR’s real-valued random-variable information. The quantum source port changes one Mathlib import, preserving both digests. CSLib, LeanCert and the other modules are rebuilt under the recipient pins. A successful port does not certify an entire upstream project or arbitrary channels.

Use model neural or model relax for a separate profile. Check its exact statement, source graph, failed applications, proof references and receipt. The network bound uses real arithmetic and full input coverage. The generated distance update assumes the translation and machine model. Reproduce extraction on a hosted runner before its Lean replay. A supplier can contain unrelated axioms or incomplete proofs. Restrict conclusions to the audited declarations and their axiom closure. Rebuild a new joint import for any other receiving environment.

Keep reference-only entries separate. The sphere-packing bound still requires a compatible port and a second client supplying global Fourier and spatial signs, normalization and regularity. Never replace these obligations with sampled values. Preserve failures and review surviving applications independently. Register permitted local evidence and read back before reuse.
