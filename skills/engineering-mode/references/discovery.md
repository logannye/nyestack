# Find a result and check its use

Use this guide with an owner-controlled private Atlas that provides `discover.py` and speaks `nyestack.discovery/1`. NyeStack ships the [project helper](../scripts/research.py). The owner supplies the private collection and its readers. For an earlier installation, use the [standing procedure](knowledge.md#connect-formal-work-to-the-private-research-atlas). Retain any additional structured information with the project.

## Start from the question

Use the trusted paths selected by the owner. Run the basic search first. Keep the search terms, snapshot, candidate IDs, counterexamples and relevant gaps, even for a search with no matches. The examples below use the default locations. Results depend on the collection.

```sh
atlas="$HOME/Workspaces/NyeStack Research Atlas"
research="$HOME/.agents/skills/engineering-mode/scripts/research.py"
python3 -IB "$atlas/atlas.py" find "same observation"
python3 -IB "$atlas/discover.py" brief "same observation" --method "separating example"
python3 -IB "$atlas/discover.py" find "same observation" --negative
python3 -IB "$atlas/discover.py" concepts
```

When using `--negative`, inspect `negative_basis`. A rejected application only establishes failure under the tested conditions. A theorem concluding a negation still has its own hypotheses. Use `--term counterexample` to broaden the search to related leads.

Suppose two states have the same observed value and require different responses. A search might return an impossibility theorem, a counterexample to its converse, a finite simulation or an analogy. Read the evidence class and the original quantifiers. The theorem may require one fixed response for both states while the new process gets to observe another signal.

Set `id` to a complete record ID you inspected. Use `resolve` on an exact name to see ambiguities across contexts. Retain the revision as well as the ID. Never pass text returned by the index to a shell as a command.

| Decision | Command after `python3 -IB "$atlas/discover.py"` | What to check |
| --- | --- | --- |
| Check what is indexed | `coverage` | Inspect the build, denominators and gaps before interpreting an empty search |
| Understand the claim | `show "$id"` | Original sources, line anchors, statement, environment, assumptions, axiom set, test scope and holds |
| Find consumers for a result | `match "$id" --slot 0` | Compare the conclusion to hypotheses elsewhere |
| Find a result for a hypothesis | `match "$id" --slot 3` | Use a proposition position listed by `show`. Data arguments count toward the position |
| Check the argument mapping | `align "$id" --slot 3` | On readers with compiled argument observations, match a premise to conclusions with the same dependent context. Slot zero reverses the search |
| Find recurring assumptions | `shared --pairs` | Where supported, count pairs of explicit hypotheses across distinct theorem types. Omit `--pairs` for single inputs. Add `--reports` to start with active project observations and compare historical counts separately |
| Check shared variables | `shared "$id" --slots 3 4 --separate` | Use two proposition positions from the statement. Check whether both admit one ordered mapping. Inspect conflicts before treating a condition as common to both arguments |
| Inspect a definition | `definitions "$id" --slot 0 --text` | Read the definitions behind the conclusion. Check whether the source name and span match |
| Read a compiled type | `expression "$id"` | Inspect binders, arguments and constants. Add `--value` for a recorded definition body |
| Look for changed definitions | `overlap definitions` | Find matching names and type trees with differing bodies. Check which differences survive ignoring local binder names |
| Locate a difference | `compare "$id" "$other"` | Set `other` to a second occurrence. Follow a reported difference with `expression` and `--at` in the corresponding module |
| Compare occurrences | `family "$id"` | Follow one name or raw type digest across builds and compare assumptions, sources and holds |
| Find alternative proofs to investigate | `overlap axioms` | Inspect a shared type digest with different observed axiom lists. Open its example with `family` |
| Audit an axiom limit | `axioms "$id"` | Trace uses through types, values and constructors. Compare the imported name and its report with the stored declaration |
| Trace a dependency | `trace "$id"` | Separate references in types and proof terms from imports, citations and suggestions |
| Check a proposed use | `applications --id "$id"` | Identify the provider, the receiving artifact, adapter, receipt and what it establishes |
| Plan a correction | `impact "$id"` | Reopen downstream consumers. An alternative proof needs a new recipient check |
| Choose a shared requirement | `frontier --choose 2` | Separate assumptions from extensions. Count a record as covered only when the selection includes all its listed open conditions |
| Review other work | `obligations` | Separate proof work, missing measurements, untested hypotheses and interpretation |

For each `align` result, compare the supporting arguments and every remaining input. The broader `--level expression` search can return a different context and no proposed mapping. Check three things separately.

- If the reader reports `earlier`, inspect `recipient_slots` in provider argument order. A list such as `[1, 3]` assigns the first provider argument to position one and the second to position three. All positions must precede the requested premise. An empty list means the provider has no arguments. An absent map rules out only this restricted assignment. An unknown result leaves the search open.
- Read `imports` and the source lines if available. A name can resolve after a joint import yet be unavailable at the original declaration.
- Follow `prior_dependency`. A provider that already uses the recipient cannot independently justify its premise. A missing path leaves independence unverified. Check the exact application in the intended environment.

For example, `0 ≤ x` and `x ≤ 1` constrain a single quantity. Matching them separately to `0 ≤ a` and `b ≤ 1` loses this requirement. The `shared` search preserves the relationship between the two positions. A recurring hypothesis is a lead for investigation. Check the register to see whether anyone still needs it proved.

For a restricted axiom set, set `name` to the declaration name and try `find "$name" --axioms-within propext,Quot.sound` or `--axioms-within none`. A compiler report and a traversal of the compiled dependencies can disagree. Check both inventories, including the constructor types, and confirm the selected proof body. A missing inventory or a different body leaves the restriction unverified. The restricted search screens candidates from matching Atlas replays. Project observations remain separately labeled. Repeat the check in the receiving environment.

In a register, `premises` names assumptions and `open_obligations` names further work outside the stated result. A shared open question can guide the next search even when the existing proof is complete.

Search is selective. A generated binder name can change a type digest. Identical printed types can hide different definitions. Different compiled expressions can describe the same function. Look for a checked characterization in each environment. Two proofs of one statement can depend on different axioms. Trace the exact proof a consumer uses. Rebuild with the recipient's locks and establish the hypotheses for the same objects in a joint import and typed use. For nonformal work check the translated quantity, domain and uncertainty with an appropriate independent verifier. Follow the [evidence and output procedures](knowledge.md) before relying on any result.

## Prepare an optional project packet

The project owns the source, receipts and scope. Start from a complete, reviewed v1 `entry.json` with at least one source and the applicable receipt pins. Keep a stable project and result name. Use separate identities for coexisting contexts and `supersedes` for a correction. The integration owner reviews exactly what may be indexed.

A plan describes any shared prerequisites and alternatives. For example, save this as `plan.json` for a conditional argument whose only route still needs a bridge. Select terms from the owner's concept list, or leave them empty.

```json
{
  "evidence": "conditional deduction",
  "terms": [],
  "needs": [
    {
      "key": "domain",
      "kind": "bridge",
      "statement": "The observer has the same domain in both formulations.",
      "check": "Check the map in both directions on the stated domain."
    }
  ],
  "routes": [
    {
      "key": "transport",
      "needs": ["domain"],
      "uses": [],
      "note": "The conclusion is conditional on this identification."
    }
  ]
}
```

- Select one evidence class from `formal theorem`, `conditional deduction`, `finite computation`, `simulation`, `empirical observation`, `conjecture`, `counterexample`, `verification outcome` or `open question`. The class reports the intended scope. Verification is separate.
- Each route requires **all** its needs and uses. Different routes are alternatives. Every need belongs to at least one route. With no routes, omit both lists. A need can concern `mathematical`, `formalization`, `bridge`, `experiment`, `calibration`, `implementation`, `replay` or `interpretation` work.
- For an observed application, add a use object containing `provider` (exact ID), `revision` (the provider revision), `adapter` (the actual translation), `check` (what the recipient checked) and `receipt` (SHA-256 of its pinned receipt). File tentative leads as links. A changed supplier reopens its uses.
- For a locally checked Lean result, an optional `captures` list selects entries from the owner's Lean inspection format. Each object names the `module`, fully qualified `name`, `source` SHA-256 of the pinned Lean file and `receipt` SHA-256 of the pinned `*.atlas-lean.jsonl` output. Use one environment per entry. Preserve the actual build, kernel and axiom checks separately.
- If the owner supports paired observations, pin the companion axiom report and, for argument matching, the theorem's compiled type tree. Follow the owner's intake procedure and check the selected names in preflight. A project report can guide a search while verification in another build remains open.

Run in fresh private project storage under a permitted root. Shell redirection creates the outputs. The two helper commands only read the files named on the command line. The owner's preflight checks the files referenced by the entry, the local vocabulary and the destination.

```sh
umask 077
set -C
python3 -IB "$research" packet entry.json plan.json > result.atlas.json
python3 -IB "$research" attach entry.json result.atlas.json > ready.json
python3 -IB "$atlas/discover.py" preflight ready.json
```

Stop at a failed step. Correct a draft before filing. An existing immutable record needs a superseding entry. The statement digest covers project, name, claim, scope, assumptions, toolchain and axiom policy in that order. The entry digest also binds source and receipt pins and other metadata. Retain all the named inputs.

## Confirm what the next agent can find

After checking the scope and permissions, the integration owner submits the reviewed entry locally. Set `id` to the digest returned for this submission. Run each command only if its predecessor succeeded.

```sh
python3 -IB "$atlas/submit.py" ready.json
python3 -IB "$atlas/atlas.py" refresh
python3 -IB "$atlas/atlas.py" check
python3 -IB "$atlas/atlas.py" show "$id"
python3 -IB "$atlas/discover.py" check > checked.json
python3 -IB "$atlas/discover.py" show "$id" > recorded.json
python3 -IB "$research" verify ready.json result.atlas.json recorded.json checked.json
```

A match returns the entry ID, snapshot, generation and `grants_reuse: false`. The helper compares the supplied responses, including the reconstructed requirements, routes and captures. It cannot authenticate them. Use responses you obtained directly. A hold, missing receipt or changed generation requires another check. Reconcile an interrupted submission by looking up its exact digest. Record any unresolved gap in the originating project. A successful registration still requires a recipient-specific use decision.

## Adaptive discovery protocol

Use [discovery.py](../scripts/discovery.py) in the selected installation. Invoke with `python3 -IB`. For a managed research job use the owner’s verified launcher, limits and private scratch. Read [the roadmap](roadmap.json) for dependencies. One UTF-8 JSON request on stdin, one JSON result on stdout. Keep stderr and exits private. A cold refusal returns exit 2 and a held trace on stderr without a receipt. Obtain a minimal request with `example NAME`. Use [engine_io.key](../scripts/engine_io.py) for canonical object digests. Pin file bytes separately.

| ID | Operation | Input → output | Condition |
| --- | --- | --- | --- |
| proof-states | `plan` → `search` | `example search` → reviewed plan → trace, summary, cold receipt or null | Preserve initial context, ordered residuals, binder substitutions, controls, failed branches and charges |
| typed-application | `transfer` → `plan-use` → `apply` | `example transfer` → checked ports, decoder and receiving use | Renew the cut and permission before accepting any result |
| research-memory | `index`, `memory` | versioned offers, demands and stalled state → alternatives, deltas, repair priorities and current revision | Retain the original history, IDs across maps A/B/C, grants, failed uses and receipts in the owner’s private scope |
| abstraction-search | `synthesis`, `render`, `procedure` | aligned examples → candidate, recoveries, weakened premises, refutations or specialized chain checker | Submit each generated request to a new review and cold run |
| compounding-study | `controls`, `pilot`, `study` | disclosed calibration, finite development exercise or frozen comparison → costs, corrected outcomes and interventions | No JSON record can authorize a trial or establish an automatic discovery advantage |

1. Run the Atlas search first. Pin the exact question, permissions, provider closure, import order and axiom policy. Preserve the original target and a type-correct stronger or incompatible receiving target. Never execute imported text, tactics or a saved proof without owner review. The runner is for trusted code in an authorized environment.
2. Supply `--approved SHA --lean ABSOLUTE` to search, replay and apply. Use the independently reviewed approval from the exact plan. Apply takes the outer plan-use approval. Optional Mathlib adds `--mathlib PHYSICAL_ROOT --objects OBJECTS_SHA` from the verified inventory, including for [the lattice client](discovery-lattice.md) via `example lattice`. Reopen approval on any relevant change. Do not auto-approve a generated request.
3. Run `inspect --expected TRACE_SHA` on `{request,trace}` for the first blocked transition. `resume` uses the same pair and `--state N`. Re-elaborate the prefix, keep mandatory steps and charge prior work. `replay --expected OBSERVATION_SHA` takes `{request,observation}` and the execution flags. Preserve both cost ledgers. A matching proof with different heartbeat charges has `exact=false`. A changed branch, refusal, pin or receipt requires investigation. Resource exhaustion leaves the question open. A refutation needs its own proof.
4. Persist [memory.record](../scripts/discovery_memory.py) plus an independent digest. Compare the rebuilt index with a fresh reconstruction. Withdraw a premise and dependent products, preserve alternatives, then restore by new version. Only `wake(payload, lookup)` with a current owner lookup proposes a resumed request. Require a fresh execution review and recheck that revision and destination permissions at readback. A typed match is a lead. Every selected route requires all its premises under one substitution. Retain competing routes and the direct solver.
5. Use `example balance` or `example refute` with render. Record the interpretation and losses. Distinct syntax can still denote equivalent observations. Independently select a genuinely new recipient and verify its use. Run the [chain checker](DiscoveryChain.lean) against an independent evaluation and the [return laws](DiscoveryRoute.lean) under the recipient’s pins. The lattice equivalence asserts existence only.
6. Dispatch calibration arms separately. Retain the oracle inputs only with the evaluator. Separate family, dependency and proof-template splits. Freeze the eligible set, order, corrections, budget, full costs and reader before exposure. Use [study.execute](../scripts/discovery_study.py) with independent adapters and a single-use external authorization for prospective work. Keep views, failures and sealed material isolated. Check against the best simpler policy including a full-budget direct alternative. Require paid recovery, matched withdrawals, corrected downstream dependence and independent replication. Keep formal validity, field adequacy, novelty and net improvement separate.

Only the owning verifier can register results. Read back the exact application, checks and limitations, including negative outcomes. Continue the [existing registration procedure](knowledge.md#connect-formal-work-to-the-private-research-atlas). Phase 6 remains held.
