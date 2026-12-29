# Apply a method to a new question

Start from the receiver. Give its question a stable ID and fix the theory, permitted assumptions, observation, units, direction and error allowance before looking at a candidate. Keep the question even after a failed attempt. A later premise or stronger invariant may solve it.

The [proof library handoff](science-foundations.md#search-with-other-workers) can project an ordered Lean interface into a frontier request. Keep the original terms and all approval records private. A proposed renaming still requires a correspondence proof and receiving check.

## Try a complete local example

From a repository checkout with the pinned Lean distribution, run

```sh
scripts=skills/engineering-mode/scripts
lean="$(ELAN_TOOLCHAIN=leanprover/lean4:v4.37.1 elan which lean)"
export PATH="$(dirname "$lean"):$PATH"
python3 -IB "$scripts/engine_methods.py" describe
python3 -IB tests/check_method_work.py --lean "$lean"
python3 -IB tests/check_ranked_search.py --lean "$lean"
python3 -IB tests/check_engine_methods.py --lean "$lean"
```

The first test supplies two questions with one repeated premise each. Both lose their original support. One client selects an eligible alternative. The other still needs a decision. The second test recovers a stronger invariant, applies it to a waiting question, refutes a reversed operation and checks a different three-child example. The last test checks refusal of unapproved external inputs. The repository tests use public fixtures. The separate record reader needs an approved Engine library.

## Ask for work

Use `method_work.py --view VIEW --pin DIGEST --trusted-local --lean LEAN`. Each pin is the lowercase SHA-256 of the **exact file bytes**, approved through an independent path. Treat executable tools, libraries and local views as trusted inputs. Never grant access from a hash supplied by a proposer. Keep views and receipts private.

Build `nyestack.method-work/1` as in `fixture` in `tests/check_method_work.py`. A [typed handoff](science-foundations.md) adds an optional `origin` SHA-256 to each method body for the ordered declaration sources. Changing it requires a new version. The independent `record` pin still identifies the actual replay object. Earlier readers reject this extended input. Keep the provider pinned throughout a run.

1. Pin the installed provider, Lean and leanchecker. Bind run, consumer, purpose, theory and a numbered sorted signature. Here a sort is a type index. A tree is an array containing a symbol index followed by its children in order. A method variable has fields `variable` and `sort`. Client questions and evidence must be ground.
2. Supply `current` and optionally `previous` with increasing epoch, nondecreasing planning time, immutable head and acquisition IDs. Provide current gate facts and owner-required guides. Route closure runs before any optional ranking. Recompute it on new facts.
3. Export only data the reader may see. Wrap visible method and evidence bodies with `reader` equal to the canonical JSON digest of `[run,consumer,purpose,theory]`. Other bodies are skipped before matching. This filter cannot secure a process given unauthorized files. Give every changed declaration, conclusion, proof or origin a new version. Put dependencies before uses.
4. Keep each external client, including past attempt IDs, costs and outcomes, its deadline and budget. A changed profile or goal needs a fresh client ID. Choose a method version, a separately fixed request, any extra typed arguments and a version or `null` per ordered port. A shared variable must resolve to the same term everywhere. Repetition consumes two positions even when they refer to one fact.

The receipt includes mandatory guides, assets, ranked offers, ordered edges, costs and causes to revisit each client. `choose` needs a selection. `reopen` means the selected version lost support. Alternatives require fresh selection. `replay-required` means the current proposal fits the declared constraints. It grants no permission and establishes no conclusion. The [work decision proof](WorkPlan.lean) checks encoded substitutions, ports and resource decisions. The owner remains responsible for the faithful view, grants, cost history and correspondence between shapes and statements.

To replay a selected conditional answer in the same invocation, supply all of `--external ID --method VERSION --record-pin POLICY_DIGEST --policy POLICY --record RECORD --request REQUEST --reviewed DIRECTORY`. The scope, object, target and remaining binder count must match. Evidence identifiers alone cannot fill the binders. Use [dependent substitution](Telescope.lean) or a checked Engine application for that step. Recheck [current support](engine-read.md) and destination authority separately at every actual use.

## Replay or extend a conditional answer

`engine_methods.py describe` reports the supported external profile, limit and theory digest. `available` describes this installation. The owner provides the reviewed external sources and objects for the five listed modules, the Lean 4.37.1 distribution and the protected policy. This profile was qualified on macOS arm64. Do not substitute binaries from another build.

```sh
python3 -IB "$scripts/engine_methods.py" read --trusted-local --lean "$engine_lean" \
  --policy "$policy" --pin "$approved_policy_digest" --reviewed "$modules" \
  --record "$record" --request "$request"
python3 -IB "$scripts/engine_methods.py" advance --trusted-local --lean "$engine_lean" \
  --policy "$extension_policy" --pin "$approved_extension_digest" --reviewed "$modules" \
  --record "$record" --request "$request" --stage "$stage" --target "$target"
```

- The `nyestack.method-record/1` policy fixes `provider`, `engine`, `tools`, `input`, `request`, `external`, `purpose`, `consumer`, `run`, `head` and `epoch`. Require explicit `allow`. Use the Engine's complete kind-21 saved record and a receiver-owned local kind-0 subject encoding the store, newest-first context and exact type. This local subject is outside the Engine command set.
- The `nyestack.method-advance/1` policy also pins `stage`, `target` and `child`. Append one encoded plan to that record in private scratch. Check the original and new endpoints, the exact extended record and the typed application. A one-step and a staged answer can have the same term while retaining different histories.
- The receipt gives the kind-22 answer digest, residual count and number of stages. A checked object term inhabits its stated formal context. Even zero residual binders do not establish a host proposition, current availability or a project effect.

## Discover a reusable representation

Use `ranked_search.py --question FILE --pin DIGEST --trusted-local --lean LEAN` with `nyestack.ranked/1`. The `example` function in `tests/check_ranked_search.py` constructs the exact schema. Pin the request, theory, provider and tools. Give each symbol its arity in `ranks`. For each side supply observations indexed by state in `read` and one operation table per symbol in `tables`. Enumerate child states in lexicographic order with the last coordinate changing fastest. Include a constant. Charge each newly attempted row and separating probe against `budget`.

The search starts from constants and closes pairs under common constructors. Equal present observations may diverge in a context. A realized separating pair rules out that summary alone. A disagreement between the implementations refutes the question. For agreement, Lean checks both projection laws on every tuple in the joint image, their common readout and realizability witnesses. [Induction](Ranked.lean) and [composition](Images.lean) then cover every finite depth. Exhausting the search budget or the certificate bound leaves the question open.

An explicit `--source` prints the checked Lean module for a decided question. Compare its bytes to the source digest in the receipt, replay it with the two named dependencies and import the result at the new consumer's exact type. Keep generated terms and counterexamples private. Record the search, certificate, changed question and each application separately. A new reusable theorem can reopen a waiting question. It cannot authorize its own adoption, change protected strategy or claim an empirical improvement.
