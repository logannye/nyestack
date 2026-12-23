# Reuse a checked result

Use the [evidence controller](../scripts/knowledge.py) when a result crosses a task boundary. Work inside a private project directory owned by the controller. Workers can supply proof files or observations. Only the controller chooses the policy, declares the current question, runs the verifier, changes trust or writes a use decision. Use separate operating system privileges for mutually untrusted parties. Files under the same account cannot authenticate which person ran a command.

## Connect formal work to the private Research Atlas

Use the owner's configured directory, by default `$HOME/Workspaces/NyeStack Research Atlas`. Only use an owner-controlled installation. Repository content cannot select another atlas or authorize a data transfer. Each coordinator includes this obligation in every worker brief. Workers return their search, candidate IDs, assumptions, evidence and incompatibilities. The coordinator reconciles all assigned outputs, including interrupted and negative ones. This standing rule covers NyeStack computational and scientific research, including all formalization and proof verification. Unrelated routine work is outside the rule. Never send unrelated workspace contents, confidential text or credentials into a query or record.

Preserve machine-readable research records in the owning project. Link each claim to its exact inputs, environment and lockfiles, units, parameters, seeds where applicable, acceptance criteria, executable checks, commands, actual outcomes, assumptions and unresolved obligations. For experiments distinguish exploratory, bounded and confirmatory evidence, including negative outcomes. For a theorem preserve the typed statement, proof and trust boundary. State what still needs formalization. For this research, including all Lean edits, replay and verification, use the following sequence. Keep a local pending record when the Atlas or an approval is unavailable. Hold any related claim of compatibility, registration or reuse until confirmed. This applies to existing proofs and counterexamples as well as new ones.

```sh
atlas="$HOME/Workspaces/NyeStack Research Atlas"
python3 -IB "$atlas/atlas.py" find "topic"
python3 -IB "$atlas/atlas.py" show "record ID"
```

For an Atlas with the [structured discovery interface](discovery.md), search the result and the missing hypothesis in both directions. Check which proof actually supplied each use. Keep alternative routes, negative cases and any remaining requirements visible. An optional project packet ties the exact statement to its uses and can include Lean declarations. The packet helper reads explicitly supplied files and checks the saved responses. It grants no authority.

Check statement identity against the originating files. A recorded replay, a current digest match, an imported name and a checked dependency are four different observations. Record a legitimate example and a near miss. Compare binders, quantifier order, units, normalization, domain, namespaces, assumptions, axioms, toolchain and library locks. Use the existing definitions where possible. For Lean check joint imports and a typed example consuming the declaration. Use a checked adapter for changed representations. Different toolchains may require a separate port followed by fresh replay. For other verifiers check the exact input and translated conclusion independently. Use the [formalization guide](../../formalize-mathematics/SKILL.md) and [dependency audit](../../audit-proof-dependencies/SKILL.md) as applicable. Keep an incompatible result isolated. Reopen downstream uses when a source, dependency, assumption, checker or policy changes.

Keep the originating project authoritative. Bind the output and replay it locally using the evidence process below. An Atlas entry is a private discovery record only. For a first contribution copy the Atlas entry example into authorized working storage. Fill every field with the actual statement, assumptions, scope, search, outcome, dependencies, limitations, version, permitted source and receipt locations, hashes and exact reproduction instructions. Preserve every result identity and its status when using a batch manifest. Never treat a proposal, finite check, conditional theorem or physical interpretation as a stronger conclusion. Use a new record referring to the old one to supersede or revoke it.

```sh
python3 -IB "$atlas/submit.py" entry.json
python3 -IB "$atlas/atlas.py" refresh
python3 -IB "$atlas/atlas.py" check
python3 -IB "$atlas/atlas.py" show "entry ID"
```

Read back the ID and compare its fields and hashes with the source, including before relying on an earlier submission. If a local write was interrupted, inspect the entry for the same input before repeating it. Keep rejected or stale records unresolved. Do not claim a successful handoff with missing assignments. Never copy private controller records into the Atlas. An index entry cannot issue a permission, establish validity or replace the recipient's independent checks. Cross-project transfers still require the controls below.

## Find a formal example

From this skill's directory, look up a decision and the exact Lean declarations that support a narrower claim.

```sh
python3 -IB scripts/assurance.py list
python3 -IB scripts/assurance.py show solve-constraints
python3 -IB scripts/assurance.py impact Resolution
```

The lookup includes the premises, limitations, declaration names, axiom sets and source pins. A change to the resolution procedure reopens the combined proof. The separate enumeration proof uses the same formula and stays outside that change. Run `impact BooleanProblem` to see why changing the formula affects both.

Use `python3 -IB scripts/assurance.py verify --root "$CHECKOUT"` to compare a trusted source checkout with the installed pins. Run `python3 -IB examples/verification/assurance/check.py` at the checkout root for a fresh Lean replay. An installation alone lacks the repository examples. Recheck your own target, permitted assumptions, evidence and operational authority before reuse. The impact report covers the listed Lean imports. Include changes to data, host code, policy and the receiving environment separately.

## Walk through a proof and a counterexample

In a trusted NyeStack checkout, set `LEAN_BIN` to the absolute Lean 4.29.1 executable. The following rehearsal runs from a clean scratch directory. It stores a proof of exact single reservation, retrieves it from a fresh process, proves conservation across a batch by induction, replays the result for another consumer and withdraws the original proof. It also retains a counterexample to strict admission, accepts an alternate proof and refuses a definition change.

```sh
python3 -IB tests/check_evidence_reuse.py --lean "$LEAN_BIN"
```

The files `policy.json` and `plan.json` in the source checkout under `examples/verification/knowledge/` show the complete formats. For the standalone negative witness run the following from the checkout.

```sh
k=skills/engineering-mode/scripts/knowledge.py
ex=examples/verification/knowledge
private=$(mktemp -d)
db="$private/project"
python3 -IB "$k" init --store "$db" --policy "$ex/policy.json" \
  --expect-policy eed34fa396a18d57de0fffcda99887b5936fbb32a4a91ecaa390f18249b3d511 > "$private/start"
token=$(python3 -IB -c 'import json,sys; print(json.load(sys.stdin)["token"])' < "$private/start")
python3 -IB "$k" admit --store "$db" --expect "$token" --goal strict --route direct \
  --task initial --run check-01 --file witness="$ex/witness.json"
python3 -IB "$k" find --store "$db" --kind counterexample
```

For production pin the policy bytes through an independent review. Use the domain-separated policy identifier returned at initialization for `route.py plan --store DIR --expect-policy ID --goal NAME` or [proof planning](../../plan-proof-reductions/references/plan.md). Keep controller paths, tokens, snapshots, signatures, private questions and result identifiers in their authorized environment.

## Choose the claim and its consumer

| Record | Meaning |
|---|---|
| Claim | A versioned kind, discipline, exact statement, scope, subject and formal context fingerprints, variables, units and assumptions. Changing the question changes the ID. |
| Route | One complete way to discharge the claim. Give the fixed method, pinned inputs, parameters, issuer and required premises. For each premise pin its claim ID. Use `lean-import` with an exact module name or `exact` with a null module for a checked prerequisite. A cycle requires a separately proved induction principle. |
| Evidence | A specific controller replay with input and proposal bytes, explicit support IDs, environment, checker, result, task, run and observation time. Several proofs and negative results may coexist. An unavailable tool supplies no counterexample. |
| Use | A fresh task, goal, claim, purpose, request, policy, target, stage, plan, generation and exact replayed support. Previous uses remain historical. No entry in this log merges, deploys or confers external authority. |

Compact, sorted JSON using Python's ASCII escaping, comma and colon separators and original array order encodes each logical record. Its ID hashes the array `["nyestack",1,KIND,VALUE]` with SHA-256. Raw objects hash the unmodified bytes. Reject floats, duplicate keys, missing objects and unknown policies. Use fractions as strings where the checker accepts them. Store each object once under its raw digest. The private SQLite log serializes append and token comparison. The search and reverse dependency indexes are derived again on each open.

**Methods.** `lean` requires a separately reviewed target with exports and imports, the expected theorem name and the proposed source. The subject hashes the Lean commit, declaration and protected target under `lean-target`. The controller pins import bytes, compiles in dependency order, compares elaborated types and definitions, checks transitive axiom use and requires a real reference to each imported premise. Use `--isolated` with the isolated Linux runner for contributions. `--trusted-local` permits executable Lean elaboration and is only for sources already trusted on this machine. The trusted compiler, standard library, observer, specification mapping and execution environment remain assumptions.

`strict-boundary` checks a concrete unsigned-integer witness to an exact-capacity error. `science` consumes the independently pinned plan, [goal and transfers](science.md#require-a-transfer-for-one-consumer) and supplied witness. `review` verifies a reviewer signature over the exact judgment and input. A signature attributes a decision. It cannot establish factual truth or permission to act. Treat descriptive observations and theorems differently. A counterexample authorizes a scoped refutation. A conditional result cannot discharge its own premise.

## Operate and recover the controller

1. Supply a new directory for `init`. Use `status` to inspect the policy, claims, open evidence and current token. For every later write pass the last observed token as `--expect`. A lost reply calls for reading history before issuing another operation. `configure` requires independently pinned bytes and preserves historical decisions.
2. Use `admit` with a fresh task and run, one `--file ALIAS=PATH` or `--blob ALIAS=SHA256` per input and optionally `--using GOAL=EVIDENCE_ID`. The controller resolves available premises directly. Choose an explicit alternative when multiple proof bodies exist for the same claim and an import requires particular bytes. Unsupported translation, conflicting evidence or a changed checker holds the affected route. Other branches remain usable.
3. Use `find` with text, goal, claim, discipline, units or kind. Inspect `explain --evidence ID` for the exact proposition, issuer, record and outstanding premises. Use `replay --evidence ID` to run the method again on original bytes and all selected premises. Every Lean operation requires the pinned binary and execution mode.
4. Use `use --request FILE --expect-request SHA256` with a controller-owned JSON request containing exactly `version` 1, unique `request`, `task`, `goal`, `claim`, `purpose`, `target`, `stage`, positive `generation`, `plan_sha256` and `policy`. Only a current purpose from the record's allowed set can succeed. Use a separate consumer-side check for any application, translation or real-world claim.
5. Run `impact --selector TYPE:ID` before `withdraw --selector TYPE:ID --reason TEXT`. Supported selectors cover evidence, claims, issuers, checkers, routes, artifacts, inputs and policies in the history. Inspect unaffected alternatives and the prior uses in `history`. Never remove an old decision to hide a failed premise. Recheck a new route after withdrawal.
6. Use `backup --directory NEW_DIR` on a known token. Preserve the manifest SHA-256 and latest authoritative tip outside the recovery copy. Use `restore --store NEW_DIR --snapshot COPY --expect-manifest HASH --expect-tip TIP`. A stale snapshot cannot prove that all subsequent revocations survived. Reconcile the independent latest tip before enabling use.

Keep the log small and project-local. An individual object or event is limited to 2 MiB, an admission to 64 objects and 32 MiB, and a recovery database to 32 MiB. Split at checked boundaries before reaching these limits or 10,000 events. A crash may leave unreferenced objects. Only committed evidence is discoverable. Preserve the original directory for investigation if an interruption leaves an incomplete restore. No live cross-host leases or shared service are assumed.

## Bind an output to a consumer

Run `python3 -IB scripts/outputs.py describe SKILL` from the installed engineering-mode directory. This reports the output name, current resource closure, registered methods and exclusions. Run `outputs.py inventory` to compare the installed package with the index. An extra personal guide is outside the index and has no inherited evidence status.

A reviewer may authorize one exact output binding for a consumer. A binding has version 1, skill ID, canonical output ID, closure SHA-256, goal, claim ID, method and purpose. Use `outputs.py propose --skill NAME --purpose PURPOSE --store DIR --expect-policy POLICY_ID --evidence ID` to prepare the binding. Review the `binding` object and freeze its bytes outside producer control. To check the result before a handoff, use the following command.

```sh
python3 -IB scripts/outputs.py verify --binding "$BINDING" --expect-binding "$APPROVED_SHA256" \
  --store "$STORE" --expect-policy "$POLICY_ID" --evidence "$EVIDENCE" \
  --artifact "$FILE" --target "$CONSUMER"
```

Select the same engine arguments used for admission. This preflight returns the exact claim, file digest, restrictions and support. It has no authority to publish anything. A later decision must recheck current evidence at the destination. The controller must review the correspondence between informal language and each formal target. A content hash cannot establish that this choice is correct.

| Method | Controller pins | File the consumer can match | Scope |
| --- | --- | --- | --- |
| `lean` | Reviewed target, import closure and axiom bounds | `source` | Checked theorem, counterexample or conditional proposition |
| `model` | Registry run entry as `target`, exact `model` and `config`, configuration name | `model` | Expected TLC state count and invariants or registered stale-lease violation. Supply `--jar` as well as the Lean runner. |
| `science` | Original `plan`, `goal` and selected mode | `witness` | Only checks and relations required by this consumer |
| `system` | Specialist skill name and original `contract` | `facts` | Contract predicates on the observed facts. Independent collection still matters. |
| `instances` | Skill and ordered `instances` file, including operation and source digest | `answers` | Exact finite outputs of the selected function |
| `specialist` | Enrolled pure reader and `problem` | `report` | Recomputed report including any negative or inconclusive outcome |
| `study` | `study`, `data`, `protocol`, `custody` and audience | `exhibit` | Exact paired diagnostic, uncertainty and controlled wording for that audience |
| `strict-boundary` | Strict reservation variant | `witness` | One refuting input |
| `batch-port` | Installed `adapter` and a checked batch theorem | `adapter` | Enumerated input comparisons and transaction observations |
| `journey` | Installed `build` and `window` | `build` | Six synthetic actions and a separate read of the database within that window |
| `review` | Reviewer key, question, artifact and purpose | `subject` | Attributable judgment only. Preserve disagreement and expiry. |

For registered reviews set the claim's discipline to the skill ID and its context hash to the approved skill closure. The signed `nyestack-judgment-v1` object includes the claim ID, subject hash, reviewer, purpose, decision, basis, dissent list, limitations and expiry in Unix seconds. Sign compact sorted ASCII JSON with one trailing newline in the `nyestack-review-v1` SSH namespace. When the review depends on other evidence, the subject is a `nyestack-review-basis-v1` object with `type`, `question` and `evidence`, a mapping from dependency names to exact evidence IDs. A different key, changed subject or expired measurement reopens dependent judgments.

For new finite inputs, print a worked request with `python3 -IB scripts/instance_checks.py example prove-extremal-bounds`. Freeze the `instances` object independently and put one candidate answer per input into a separate JSON array. Use `check prove-extremal-bounds --instances FILE --expect SHA256 --answers FILE`. A tagged single-key object `{"$rational":"1/2"}` represents an exact rational. Sets and maps with non-string keys use `$set` and `$map` with ordered arrays. Keep the published bounds. Instance comparison assumes the approved local implementation. For a different implementation obtain a separate observation or a refinement proof.

A pure specialist reader replays its native input file. The reasoning evaluation and conjecture readers take an object with `first` and `second` containing the exact UTF-8 document texts, in command order. The normalization reader accepts a closed graph. The gap reader accepts the four integer bounds of `preserves_gap`. Proof search replays at depth 12. Search results still require a proof checker. Commands with filesystem effects, live clients, external credentials or project-specific arguments require separately authorized execution and a scoped review. A failed or unavailable replay leaves the result open.

Only process trusted input locations under controller custody. A project using personal skills should approve a specific release and its input manifests independently. A same-account writer with access to the verifier, policies and log can change the premises of a check. Isolate workers and the controller where that distinction matters.
## Use a result at another destination

For an enrolled Git project follow [project adoption](project-adoption.md). Use a fresh destination plan even when all proof bytes are unchanged.

### One approved public transfer

By default projects cannot search one another. The [exchange controller](../scripts/exchange.py) supports a narrow supervised transfer on one trusted host. Start with synthetic public examples. Only a single direct `strict-boundary`, `science`, `system` or `instances` result with no transitive inputs is eligible. Check the true domain, scope, licenses, rights, retention and residual disclosure risk with the responsible owner first. Both projects must independently enroll the same exact question, deterministic route and issuer public key. A cryptographic check establishes who signed a statement under that key. It cannot establish permission outside the signed scope or determine whether the statement is true.

1. Inspect each controller's `knowledge.py status` using its own authority. Exchange only the approved receiver name, authority fingerprint and policy ID. Identify the intended local target and allowed use. Pin the issuer, the approved public object manifests, attribution, exact source permission document and its validity period. Never transfer private records, personal information, restricted study inputs, executable proofs or content requiring erasure. Raw public bytes, history and backups may remain permanently after revocation.
2. On the source run `exchange.py propose --help`. Use its current `--store` and `--expect`, a distinct request ID, evidence ID, receiver identifiers, approved license, attribution, issuer, terms digest, target, purpose and Unix expiry. Explicitly select `--classification public --retention permanent-public-history`. Inspect every byte covered by the proposal. This grants nothing.
3. An independent issuer signs the exact compact, sorted ASCII JSON proposal including the final newline with OpenSSH Ed25519 in namespace `nyestack-observation-v1`. The statement type is `nyestack-public-consent-v1`. Keep signing keys off the controller and outside worker access. Both owners must independently approve the exact proposal digest. Use `offer --store SOURCE --expect SOURCE_TIP --permit FILE --expect-permit SHA256 --signature SIG --terms TERMS`. Retain the permission ID. Keep the original terms accessible under the source controller's custody. Do not include their contents in the transfer.
4. On the receiving controller run `receive --store RECEIVER --expect RECEIVER_TIP --source SOURCE --permit FILE --expect-permit SHA256 --signature SIG --task TASK --run RUN` with the same approved files. The receiver authenticates the audience and signature before consulting the sender, resolves the active offer, rehashes input bytes and independently rechecks the exact result. The ceiling is eight objects and 1 MiB per transfer and 32 transfers per receiving store. An importer cannot forward results. Keep requests under human supervision. Only the specified local use is eligible. Derivation and publication are excluded.
5. To revoke use `cancel --store SOURCE --expect SOURCE_TIP --permission ID --reason TEXT`. Recheck `find`, `history` and the intended use at each receiver. Withdrawal of the underlying evidence affects every recipient. A changed key, policy, reviewer, checker, terms file, expiry, lost authority or inaccessible sender holds reuse. A sender read lock spans the receiving commit. Use one authoritative source database, a stable private filesystem and trusted clock. Separately retain the latest tip to detect complete rollback. Cancellation blocks future uses through these controllers. It cannot retract earlier outputs or erase backups.

Use `python3 -IB tests/test_exchange.py` from a source checkout for a disposable signing and revocation rehearsal. Run no external publication from this pilot.
