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
~~~

- show → original question, previous model review, residual, pinned source and related applications. A source can supply only a definition or one ingredient. Keep the scope of the previous assessment.
- find → core, optional, source and client declarations. Filter by name, structure, conclusion head, repeated --symbol or ordered --binder 0=HEAD. related compares source declarations by conclusion head, matching argument positions and existing structure tags. Treat every proposal as a lead.
- type → ordered telescope. Nonnegative integers reference earlier arguments. A large term uses nodes in order, where −1 denotes the first node, −2 the second and so on. Each node can use only earlier nodes. The final node is the root. Pass --expand for the full tree. $0 refers to the nearest local binder. Shape is a retrieval aid. Confirm the complete Lean statement in the selected profile.
- module → take the module name from type --profile client. Read the dependency order and digests under the locked compiler and Mathlib profile. Add --source for just that receiving file. Preserve notices and test a typed application before reuse.
- route → reviewed claim, limits, boundary examples and alternative witnesses. Each proof requires all its listed references. Check the full dependency graph and actual hypotheses before relying on the result.
- frontier → remove one or more named references, optionally --restore an already withdrawn name. Recompute from the immutable snapshot. A route needs a surviving witness and all controls. This simulation follows known references in receiving modules, including types. It stops at imported declarations. Replay the complete profile on changes to dependencies, versions, objects or source.
- Continue via --offset and --snapshot from the preceding page. Refuse mismatched snapshots. The commands neither fetch sources nor modify the Engine or Atlas.

## Reproducible verification

[Source lock](intake/sources.json) → [clients](intake/clients.json) → [routes](intake/routes.json). Each client is one fenced source, directly extracted and hashed. The [catalog](intake/catalog.json) maps IDs to module, source spelling, one-based line and file hash. Receipts bind those bytes and the generated telescopes. Types and definition bodies have separate SHA-256 commitments over canonical expressions. For theorems, retain source hashes, checked statements, kernel replay, axioms and references extracted from proof values. The receipt omits full proof terms. A referenced theorem can still be mathematically redundant.

Use a fresh isolated environment. The hosted checker builds the pinned external modules from source against Lean 4.37.1 and the reviewed Mathlib dependency set. Official distribution objects and the pinned Mathlib cache remain inputs. Check both independently. The hosted verifier also requires the reviewed Linux object inventory before compilation. Fresh kernel replay covers the selected rebuilt modules, every native and receiving dependency staged with them, and their joint import. The index probes upstream declarations in a separate import. A probe does not replay the entire upstream library. Allowed axioms are propext, Classical.choice and Quot.sound. No native proof shortcut, dependency installation in the core, or unrestricted external provider is implied.

Use the provider returned by check only after independently reviewing the installed revision. For offline replay, the layout under ROOT requires clean original Git checkouts at mathlib and the six provider IDs in the lock. Prepare Mathlib’s exact package checkouts under .lake/packages and its required build objects in advance. No upstream build script for an outside pilot runs here. Use an independently approved physical directory, read-only inputs and a separate private scratch directory. Review the release digest and the actual objects separately before supplying their pins.

~~~sh
python3 -IB "$S/intake_replay.py" inspect --trusted-local --pin "$PROVIDER" --lean "$LEAN" --root "$ROOT"
python3 -IB "$S/intake_replay.py" replay --trusted-local --pin "$PROVIDER" --lean "$LEAN" --root "$ROOT" --objects-pin "$OBJECTS" --scratch "$SCRATCH"
~~~

The Statlib joint-law definition and composition results are selectively adapted under a separate name with [license](intake/Apache-2.0.txt) and notices in the source. This avoids colliding with PFR’s real-valued random-variable information. The quantum source port changes one Mathlib import, preserving both digests. CSLib, LeanCert and the other modules are rebuilt under the recipient pins. A successful port does not certify an entire upstream project or arbitrary channels.

Keep reference-only entries separate. The sphere-packing bound still requires a compatible port and a second client supplying global Fourier and spatial signs, normalization and regularity. Never replace these obligations with sampled values. Preserve failures and review surviving applications independently. Register permitted local evidence and read back before reuse.
