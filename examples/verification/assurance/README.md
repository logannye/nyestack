# Reusing a checked result

Start with the [guide map](GuideMap.md) to find a claim, its assumptions, the Lean source and a nearby failure. The 33 entries in Phase A2 build on the [declaration, application and composition interfaces](../capability/README.md). The final entry tests a new use after the shared library was frozen.

Consider a triangle. Can we choose at least two vertices with no edge between them? [BooleanProblem.lean](BooleanProblem.lean) proves that the six clauses describe exactly the legal selections. That link matters. A proof about the wrong clauses could be perfectly valid and answer the wrong question.

## Run the checks

Use a trusted repository checkout, Python 3.10 or later and Elan with Lean 4.29.1 installed. Run the commands at the repository root.

```sh
python3 -IB skills/engineering-mode/scripts/assurance.py list
python3 -IB skills/engineering-mode/scripts/assurance.py show solve-constraints
python3 -IB skills/engineering-mode/scripts/assurance.py verify --root .
python3 -IB examples/verification/assurance/check.py
python3 -IB tests/test_assurance.py
python3 -IB tests/test_assurance_recipient.py
```

The lookup commands also work from an installed engineering-mode directory using `scripts/assurance.py`. Pass an absolute checkout path to `verify` there. That command checks source identities and the declared dependency graph. It does not compile proofs. A global installation contains the catalog and checker descriptions. The examples live in the source repository.

The full replay builds 25 new Lean modules and 17 existing modules, asks `leanchecker` to replay each, imports them together, checks 204 named declarations and exercises the public consumers. JSON goes to stdout and progress goes to stderr. A nonzero exit leaves the result open. Supply `--lean PATH` to use an exact toolchain directly. Its sibling `leanchecker` is required. The repository runs this public replay in the formal examples workflow and uses a separate, parent-controlled observer for the enrolled modules.

## Which evidence survives?

```sh
python3 -IB skills/engineering-mode/scripts/assurance.py impact Resolution
python3 -IB skills/engineering-mode/scripts/assurance.py impact BooleanProblem
```

| Changed input | Evidence to recheck | Other evidence |
|---|---|---|
| [Resolution](Resolution.lean) | The five-step derivation and the [consumer](TriangleRules.lean) that imports both paths | [PrefixCover](PrefixCover.lean) checks a partition of all eight assignments. It imports no resolution code. |
| [BooleanProblem](BooleanProblem.lean) | Both proofs and their joint consumer | Module-level review also reaches the game through PrefixCover. A more precise reuse decision needs the actual reads. |
| A previously permitted declaration | The application whose recipe read it | [CheckedUse](CheckedUse.lean) exhibits two ways to compute seven. One survives an argument change, while the old dependent recipe fails. |

The checker builds two proofs of the same `CNF.Unsat` statement, then derives the original graph conclusion along each path. It changes one pivot in private scratch, demands a failure at the old acceptance theorem, and rebuilds the counting proof without the good resolution object. It also checks a satisfiable change to the formula. Rejecting a bad derivation alone says nothing about satisfiability.

Paths run from a consumer to a provider. The report gives a shortest path to a changed module for each affected consumer and lists the remaining modules. [SupportPaths](SupportPaths.lean) checks the path lengths and closure of the remaining set for both examples. The report covers the declared imports. Account for changes to policy, authority, time, input data, build tools and external writers independently. A disconnected module can still need review.

## Applying a rule to a new question

1. **Fix the question.** Specify the input domain, output type, permitted assumptions, interpretation, units and effect authority. Keep the original statement available for comparison.
2. **Inspect the law.** The lookup gives the displayed Lean signature, module digests and the kind, type digest, shape and axioms of each declaration. The contract digest includes the guide and its application examples. It identifies a declaration package. It conveys no permission.
3. **Supply the evidence.** In [LawPorts](LawPorts.lean), a checked application needs both admissibility and a successful check on the requested result. Retain the original dependent answer when later steps need data. Use a propositional rule when only the proposition matters.
4. **Reconstruct the final answer.** Check all substitutions and shared indices in the receiver. Preserve unmet premises. A search that uses its last step without a proof returns a residual goal. Only a checked counterexample or contradiction can establish a negative answer.
5. **Record the use.** Retain source digests, the receiving statement, actual dependencies, compiler, assumptions, outcome and the nearest rejected case. Use the [evidence controller](../../../skills/engineering-mode/references/knowledge.md) for cross-task claims.

Some examples illustrate why the last mile matters.

| Result | Checked scope | What can still go wrong |
|---|---|---|
| [Dirichlet estimate](Dirichlet.lean) | The endpoint bound B and residual bound M imply a uniform bound B + M(b − a)²/8 under a specific expansion. The worked polynomial reaches 1/40 at the midpoint. | A claimed bound of 1/41 fails there. A general application owes the analytic expansion and both endpoint bounds. |
| [Linear bounds](LinearBounds.lean) and [observation model](ModelBridges.lean) | Two attaining points and support certificates give an interval from 3 to 4. A separate proof maps the discrete survey into that region. | The relaxation also allows 7/2. That value cannot be a discrete count. |
| [Observation policy](ObservationPolicy.lean) | One action must work across the full set of indistinguishable states. The finite search covers the specified horizon. | Pairwise agreement can conceal an empty common intersection. |
| [Attempt accounting](Accounting.lean) | A frozen roster counts each case once, retains cost on retries and keeps a critical breach visible. | The grading rule, completeness of logs and decision to promote a change require independent review. |

## Transfer trial

The [protocol](Trial.md) selects one of six candidate families using the hashes of 24 frozen shared modules. The packaging pass removed a final blank line from 15 of those sources. The replay restores that byte in memory only for checking the original draw and checks the shipped sources under their own pins. The [original draw](trial.json) selected strategic interactions at index one. The [question](game.json) fixes both teams' payoffs and a separate observatory objective. The [fresh consumer](FreshConsumer.lean) reuses the prefix checker and the application rule.

With both teams rushing, neither can improve among the three internal actions. Adding exit gives each a gain of one point. The old zero count is wrong for that menu. Both calibrating is stable and scores eight. Both reserving scores ten, but either player can improve individually. Stability and social optimality differ.

The replay compares every payoff, objective value and unilateral gain with Lean. It submits all 16 full-menu profiles and nine restricted profiles to the existing strategic interactions checker, then requires rejection of the old stability claim. The family names were known in advance. This is a single synthetic transfer, with no estimate of discovery rate or generalization. Keep the original draw if the library changes. Recheck the same consumer and retain failures.

## Software boundary

[Recipient](Recipient.lean) models one job with a principal, tenant, resource, action and job number. A writer carries a generation, worker and attempt. Grant and clock checks occur at the modeled effect. Reconciliation within 16 ticks can return the original receipt even after the grant ends. A conflicting payload cannot replace it. After the window a lost reply may remain unresolved. The marker still prevents a second effect.

[CommitCuts](CommitCuts.lean) proves recovery and idempotence for each prefix of a journal with an atomic commit point. The [SQLite example](recipient.py) runs a separate implementation. The [observer](observe.py) checks all four tables in a new read transaction after every call. It compares 392 histories, 1,456 transitions and ten reply kinds with the [Lean vectors](AdapterCases.lean). The [tests](../../../tests/test_assurance_recipient.py) also stop a writer at seven points, retry, reopen and check conflicting connections. A known receipt by itself cannot detect a truncated record table.

Treat owners, assignments and ticks as authenticated inputs to a synthetic exercise. Use a fresh private database. The executable imposes nonnegative signed 64-bit values, 65,536 payload bytes, at most 4,096 records, a positive record width and a 256 KiB command limit. Process stops give finite observations. The connection to the abstract commit point depends on the storage environment. See SQLite's [transaction documentation](https://www.sqlite.org/lang_transaction.html), [atomic commit assumptions](https://www.sqlite.org/atomiccommit.html) and [synchronization settings](https://www.sqlite.org/pragma.html#pragma_synchronous). Power loss, compromised callers and production authentication remain outside this exercise.

## Engine replay

Use the matching, independently obtained Phase 0 completion archive and Lean 4.37.1. Set `ENGINE_ZIP` to its absolute path. Local data stays in the receiving environment. The public checks never need this archive.

```sh
python3 -IB examples/verification/assurance/check.py --version 4.37.1
python3 -IB examples/verification/assurance/check.py --engine "$ENGINE_ZIP"
```

The [ten clients](Interop.md) use the complete calculus. The loader checks the ZIP digest and the inventory of 29 members before compiling the combined source. It never executes scripts from the archive. It checks 43 named client declarations, replays 41 bundle cases and five reissues against 19 fixture histories, and compares 192 outputs or refusals. Ten bundles are current, four are valid only in isolation, and 27 fail. Eight of the ten current transfers fit the bounded storage profile. One exceeds the record count and one exceeds the transport limit. The outbound case keeps different proof terms with the same answer distinct, even when two ledger histories use the same key.

To read one proof, supply the authoritative ordered history, the exact request and the proposed fragment as separate binary files. The receiving policy supplies the version, generation and slot. Choose a new result path on a private filesystem supporting hard links.

```sh
python3 -IB examples/verification/assurance/check.py --engine "$ENGINE_ZIP" \
  --history "$HISTORY" --request "$REQUEST" --fragment "$FRAGMENT" \
  --permit "$VERSION" "$GENERATION" "$SLOT" --result "$RESULT"
```

On success the command writes the checked standalone record with owner-only permissions and prints its length and digest in `engine.received`. It refuses an existing path. Preserve the original history, request, fragment and policy alongside the result. This command has no authority to edit a ledger. Check the current history again before an external effect.

### Compiler differences

Both runs check the canonical elaborated types of the same 204 declarations. The [catalog](../../../skills/engineering-mode/references/assurance.json) uses the 4.29.1 displays and fingerprints. Each declaration's `engine` object specifies only the changes for 4.37.1. Type changes are refused. The six changed definition bodies are `CNF.Resolution.replay`, `Cube.check`, `Hitting.Model.value`, `Recipient.run`, `Sensing.Game.possible` and `Support.within`. All six are recursive. The second build adds standard axioms on 69 declarations. The number of axiom-free declarations moves from 63 to 62. A use requiring a smaller trust base must check its own closure.

Type identity does not establish equivalence of changed definitions. Each toolchain recompiles and rechecks the applications independently. The two replays also compare concrete observations against common pinned inputs. The public protected checks use Lean 4.29.1. External compatibility applies to the pinned Phase 0 release only.

## Updating the map

After reviewing a change, check the affected applications and controls in the relevant environment. Review the [target manifest](../../../skills/engineering-mode/references/formal-targets.json) and interface pins independently of the proposed proof. Any protected changes must pass the separate successor process. Regenerate the readable map from approved declarations with `python3 -IB examples/verification/assurance/guide.py > examples/verification/assurance/GuideMap.md`. Run the checks above and regenerate the repository resource index.
