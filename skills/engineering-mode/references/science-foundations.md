# Reusing a mathematical argument

Which part of a previous proof survives in another field? Begin with the receiving statement. Write down the requested answer, binders, observation, units, assumptions, allowed axioms and the condition under which the recipient would accept it. Keep the original vocabulary. A translation has to explain both what it preserves and what it forgets.

## Find the nearest statements

Run these commands against a reviewed checkout. In an installed client use the actual selected `engineering-mode/scripts` directory instead. Use a private task file for sensitive questions.

```sh
S=skills/engineering-mode/scripts
python3 -IB "$S/route.py" plan --query "Prove type preservation under beta reduction" --proofs --json
python3 -IB "$S/proof_library.py" explore --overview
python3 -IB "$S/proof_library.py" explore --question M30
python3 -IB "$S/proof_library.py" explore --structure invariant --anchors-only
python3 -IB "$S/proof_library.py" explore --guide verify-computational-models
python3 -IB "$S/proof_library.py" explore --law invariant-transfer
python3 -IB "$S/proof_library.py" explore --theorem NyeStack.UniversalMaps.least
python3 -IB "$S/proof_library.py" explore --uses NyeStack.TentEnergy.exactEnergy
```

For the theory subset use [intake](intake.md). Query an original ID, match an observation and its units, then select a proof and its ordered witness contract. Resume missing premises only under identical pins. Test an application in its destination and withdraw changed suppliers before reuse. The original model assessments retain their scope.

The planner resolves duties, facts, checks and paths first. Its optional `--proofs` result is a search aid. When unavailable, restore the reviewed package and check again. The [question set](research-questions.json) preserves the four source lists and their verbatim example questions. The IDs, fit and anchor flags classify development cases. They say nothing about formal validity. A subject for which only the problem is recorded remains searchable.

The planner can suggest a guide from the same question map, using only your request. A suggestion marked with a question ID shows the uncommon words that prompted the match and whether the guide is specific or adjacent. The current retrieval rule requires at least three words that each appear in at most eight questions, with a clear lead over other matches. A topic match provides no evidence for the theorem and adds no mandatory guide. If the question file is absent or its hash differs, this extra suggestion is unavailable. The ordinary planner still runs.

Each priority question includes a scope review. `exact_model` means the reviewer matched the result to the stated mathematical model. `restricted_case` means the cited result covers a special case. Read `assumptions`, `limitations` and `residual` with the listed declarations. For example, C22 checks a supplied interval invariant for a counter. A new program needs its own sound transfer or a verified analyzer. Every discovery stays open pending replay and receiving checks. A changed review changes the versioned question reference.

Try a question in your own words, such as “Does this rule on a quantum state still work with an untouched partner?” The planner can suggest complete positivity from nearby clues and show which words it used. Check the system, the allowed extensions and the order of the quantifiers. The planner may offer several interpretations or none. These suggestions cannot establish a premise or add a required guide.

- **Domain.** Search with `--query`, a source ID, a question or an alias. Use `--family 01` through `--family 12` for a counting group. One problem can point to several structures. M07 and C19 have the same text. First compare the language and the reduction relation before sharing an application.
- **Structure.** Read the ordered arguments and the preserved and lost observations. Use `--conclusion HEAD`, `--binder 0=HEAD` and repeated `--symbol NAME` with names from the observed terms. Repeats constrain multiplicity. An identical outer operator alone cannot identify two statements. Try the receiving query and guide query separately. `find` retains its stricter all-words search.
- **Frontier.** Read the exact obligation and limits before selecting a law or a client. `--needs` and `--direction` filter core entries. `--have` reports premise labels and can reorder candidates. The corresponding proof terms still have to be supplied. `waiting` lists editorial links. Use the private ledgers below to see actual requests and uses. `--limit` bounds the shortlists and `--offset` advances through matching questions.

A reference identifies the exact version. A type describes what is wanted. A term supplies a candidate. The context fixes its meaning. An abstraction identifies parameters that vary together. An application binds them to a particular recipient. Preserve all six roles across a restart.

## Replay a core proposal

```sh
python3 -IB "$S/proof_library.py" describe --lean "$LEAN_BIN"
python3 -IB "$S/proof_library.py" show --sources arbitrary-meets invariant-transfer
python3 -IB "$S/proof_library.py" replay arbitrary-meets invariant-transfer --signatures \
  --lean "$LEAN_BIN" --pin "$PROVIDER" --tool-pin "$TOOLS" --trusted-local
```

`LEAN_BIN` is the absolute distribution executable. Compare the provider digest and binary pair with independently authorized pins. A locally printed hash alone cannot authorize code. The [core catalog](foundations.md) checks source closure, kernel replay, empty axiom reports on selected endpoints, and proof dependence from application to law. With `--signatures` the reader observes every law's arguments, including implicit and instance binders, in declaration order. The [additional table](proof-science.json) uses this same contract. The replay also returns `declarations` with the full ordered signatures of applications, challenges and related theorems alongside the laws. A shared declaration has one signature even when it has different roles in two entries.

For instance, run `proof_library.py explore --theorem NyeStack.TraceCompilation.iffTrace`. The entry keeps its main law under `signature`. Its `matched` field reports the named result's own role and signature. Binder and symbol filters then apply to that specific result. An unqualified shape search selects core laws and optional targets. Project the exact name in the handoff. A challenge identifies a limit on the claim and cannot justify a positive assessment by itself.

Core `references` lists the direct mentions of other catalog declarations in the type or proof, in both directions. With `--uses NAME`, check the matching `consumers` and their roles. This search can also return optional targets that explicitly require that dependency. A missing direct edge leaves indirect dependencies through helper declarations open. Check the replayed source closure before drawing a conclusion about independence.

To refresh the read-only search index, choose a fresh file in a private directory as `CANDIDATE` and run the following from the checkout with the same approved pins. The command ignores prior search results and replays all eight core tables. It checks repeated declarations across imports and writes only the candidate table to standard output. Keep the current provider intact while comparing. After reviewing any change, refresh the checkout's registry and recheck every consumer.

```sh
python3 -IB "$S/proof_library.py" rebuild-signatures --lean "$LEAN_BIN" \
  --pin "$PROVIDER" --tool-pin "$TOOLS" --trusted-local > "$CANDIDATE"
cmp "$CANDIDATE" "$S/../references/proof-shapes.json"
```

For C22, [transport](InvariantTransfer.lean) maps the initial states and every transition into a system whose invariant can be pulled back. The integer projection of the counter forgets time. A Boolean signal model needs its own update relation and observation. Adding a simultaneous step can invalidate its exclusion proof. For M96, [column balance](ColumnBalance.lean) uses cancellation for each entry of a stock ledger, including the coefficient and the unit of every observation. A source term persists. A local differential equation needs a separate transport and localization argument.

For a [compiled expression](TraceCompilation.lean), a successful run records both the result and the order of input reads and literal pushes. Apply `iffTrace` to recover a source derivation and the exact trace, or use it in the other direction to predict the observation. Matching the number alone can hide a reversed pair of operations. The model makes no claim about timing or hardware.

## Inspect a richer profile

The [optional cases](advanced-clients.json) have exact imports, source hashes, root declarations, scope and proof dependencies. Each linked reference contains the complete Lean module. The [imported statements](advanced-imports.json) record source identity and type separately. These materials are proposals for use under a separate profile. Keep their search path out of core replay.

```sh
python3 -IB "$S/proof_optional.py" describe
python3 -IB "$S/proof_optional.py" inspect --root "$MATHLIB" --lean "$LEAN_BIN" \
  --pin "$PROVIDER" --tool-pin "$TOOLS" --trusted-local
python3 -IB "$S/proof_optional.py" replay --root "$MATHLIB" --lean "$LEAN_BIN" \
  --pin "$PROVIDER" --tool-pin "$TOOLS" --objects-pin "$OBJECTS" --signatures --trusted-local
```

Supply a clean, physically resolved Mathlib checkout matching the [lock](lean-environment.json), all eight dependencies, reviewed licenses and built objects for the client imports. Use an independently verified inventory to authorize `OBJECTS`. Its digest covers the environment returned by `inspect`, including a map digest over relative object paths, owning packages and exact bytes. The commands never install or download dependencies.

The verifier checks the distribution, dependency tree and provider, compiles the sources, replays individual modules and compares their declarations. For each named case it checks required and forbidden dependencies through local declarations, generated helpers, reviewed native imports and versioned clients. A client can import another client only by locking its source hash in the same profile. The reader rejects cycles, checks the source against the observed import list and replays suppliers before consumers. The walk includes statements and proof terms. It stops at bundled and Mathlib constants. Exclusions must name declarations in the observed graph. The verifier also checks that each listed imported signature belongs to its source module. It imports all clients together, compares the ordered telescopes and runs a fresh joint kernel check. It rechecks the environment and provider after replay. Inspect the actual axiom set on each target. The ceiling is `propext`, `Quot.sound` and `Classical.choice`. Admission to a different installation or the active core requires its own review. For another proof assistant, retain the original verified judgment and explicitly check the translation in the destination.

For example, [the adjustment adapter](advanced-finiteclient.md) maps normalized finite weights to a probability measure. It recovers [the finite statement](advanced-conditioning.md) from [the countable-strata theorem](advanced-adjustment.md) without invoking the original finite proof. Its test then applies both proofs to the same population and changes the observation rule to break consistency. Use `explore --uses NyeStack.Adjustment.adjustment` to see which cases require the general law. The listed requirements are selected by the author. A replay checks each requirement against the compiled graph.

## Search with other workers

Use owner-reviewed private files. The CLI pin is SHA-256 over the exact file bytes. Nested identifiers use `engine_io.key` over canonical JSON. Retain the original materials and the actual grant behind each identifier.

```sh
python3 -IB "$S/proof_library.py" generalize --task "$EXAMPLES" --pin "$EXAMPLE_PIN"
python3 -IB "$S/proof_library.py" handoff --task "$REQUEST" --pin "$REQUEST_PIN"
python3 -IB "$S/proof_library.py" progress --task "$LINKS" --pin "$LINKS_PIN" \
  --db "$FRONTIER" --store "$PROJECT_STORE" --trusted-local
```

**Generalize.** Use `nyestack.abstraction/1` with `provider`, a sorted method `signature` and two arrays, `examples` and `probes`. Give every case a fresh reference, a method profile, a ground goal and ordered ports. The profile binds the observation, direction, units, assumptions, domain and error. The same column of differences across all supplied examples gives a single variable wherever it occurs. Recovery must reconstruct every example. Inspect free arguments that a goal cannot determine, context changes, term counts and probes that repeat an input. Include a near miss and a different use. The program cannot establish that the person or process posing the test was independent.

**Handoff.** The `nyestack.lean-frontier/1` document contains `manifest`, `operations` and `external`. Begin with the [frontier](frontier.md) format. Leave its generated `fixed` and `view.signature` fields out, and set `view.previous` to null. Replace goal, conclusion, port, pattern and premise terms with objects containing `name` and `part`. The latter can be `statement`, `conclusion` or a zero-based binder index. Supply external names with `source` and `signature` only for new local declarations. A local name cannot replace a provider.

An ordered vocabulary of up to 192 operations specifies which operation names the search may rename injectively. Each projection can expose at most 16 distinct names. A rigid fingerprint keeps binder positions, modes, dependent prefixes and repeated occurrences. The worker sees a numeric proposal job. The owner retains the private mapping, including versioned references and sources. Anonymous syntax can still reveal a recognizable problem. Review the permitted disclosure. A pattern match leaves all mathematical translations open. Use the resulting manifest with the existing frontier owner. Never dispatch the entire private response.

**Progress.** The `nyestack.proof-progress/1` document contains `provider`, `targets`, `frontier`, `project` and `replay`. Key each target by the external ID. Give it `questions`, `investigation`, `kind`, `goal`, `request` and `search`. Use the owner’s investigation ID to keep aliases from counting as independent projects. The search pin is the key of the ordered pair of projected goal and exact question record. The frontier object supplies `cut` and `revision`. The project object supplies `token`, `policy` and reviewed `links`, each identifying an operation, output path, request and the key of that application in owner status. Omit a path argument when its source is null. Use a null search pin without a frontier.

Review the exact groups before tackling a high-demand premise. A shared target shape in different contexts only suggests an adapter. Supply the independent replay queue’s total `slots` and `pending` count. A saturated queue yields zero suggested new leases. Worker limits, the frontier grant and available disk still control dispatch. This view grants no authority.

For an old request, retired use or withdrawn support, reopen the affected application. The [project owner](engine-use.md) must perform a fresh read even if the last observation matched. A valid independent argument can be selected only through its own checked application. Rebuild the view after any version, premise, tool, permission or ledger change. Register the findings and failed transfers using the [knowledge procedure](knowledge.md). Use the [comparison protocol](engine-study.md) to account for the cost and effect of reuse separately.
