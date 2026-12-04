# A stronger plan on unchanged code

A builder can add a required check while a worker still holds a receipt for the old plan. The commit and tree are unchanged. A new acceptance decision must check the current assignment, its plan and all required results. An already published green must also stop authorizing work when the assignment advances. Historical acceptances remain useful for audit.

## What the tools checked

[TLA+ model](Plan.tla) and [TLC configuration](Plan.cfg). One fixed head and tree have two ordered generations. Generation 1 requires `baseline`. Generation 2 adds `adapter`. Receipt results may arrive late, in either order or more than once. The authority can strengthen the plan once. Publication is atomic and each issuing generation can contribute at most one historical acceptance.

| TLC experiment | Observed result |
| --- | --- |
| Check the reference model exhaustively | 74 generated states, 18 distinct states, zero states left. Every published row belonged to the current generation when published and covered its declared plan. Every actionable row still belonged to the current generation. |
| Disable the generation comparison at publication | A delayed generation 1 receipt publishes under generation 2. |
| Disable the generation comparison on reads | A formerly valid generation 1 acceptance still serves green after the transition. |
| Allow publication with the baseline alone | Generation 2 publishes without the adapter check. |
| Ask whether both generations could ever earn acceptance | A seven-state witness earns generation 1, strengthens the assignment, records both generation 2 checks and earns generation 2. This establishes reachability. Eventual progress under arbitrary scheduling remains unproved. |

The [Lean predicate and theorem](Acceptance.lean) cover all finite lists of natural-number check IDs. `permits_exact` proves both directions. A receipt passes exactly when its generation and digest equal those of the current plan and it includes every required ID. Extra results, ordering and duplicate IDs do not change the membership requirement. Four concrete examples cover a valid receipt, a stale generation, a different digest and a missing check. Removing each of the generation, digest and coverage clauses independently makes both the general proof and its corresponding concrete example fail. Lean reports exactly `propext` and `Quot.sound` as axiom dependencies. The source includes no added axioms or proof placeholders.

## Correspondence and limits

The [cross-language comparison](../../../tests/check_gate_correspondence.py) runs the actual Lean predicate and the shipped Python planner and decision function on 104 cases. It enumerates every nonempty subset of three required IDs, every subset of those checks reported as passed, two generations and two configuration digests. The Git candidate, target and other configuration are held fixed. The Lean digest identifies the configuration in this experiment. Python binds that configuration, the generation and the assigned obligations into its actual plan digest. Both accept seven cases and hold the other 97. Two additional controls show an intentional difference. A duplicate or unsolicited receipt can satisfy Lean's membership predicate, while the shipping gate holds it. The shared domain assumes a single correctly attributed passing receipt per reported ID and no unsolicited results. This is bounded correspondence evidence. It does not establish an unbounded refinement or authenticate evidence. From the repository root run `python3 -B tests/check_gate_correspondence.py --lean "$LEAN_BIN"`.

The [SQLite schedules](../model/plan_epoch.py) exercise the same two failure cases. `Strengthen` corresponds to the guarded update of the authority row. `Observe` corresponds to recording an observed result, which the SQLite fixture represents as receipt rows with bit masks. `Publish` corresponds to a conditional insert, and `Actionable` to the join with current authority. The SQLite fixture also checks the digest and the fixed head and tree. This correspondence is by named scenarios only. No verified extraction or refinement ties either formal artifact to SQLite, a production service or a hosted check.

TLC enumerated this bounded state machine. It abstracts storage transactions as atomic and omits crashes, network failures, leases, multiple heads and unbounded plan changes. Lean assumes its caller supplied the authoritative plan and genuine results. The theorem has no model of concurrency, signatures, digest collisions, dependencies between check IDs, or the truth of the checks themselves.

## Replay

From the design bundle directory, set `LEAN_BIN` to the installed Lean 4.29.1 executable, `JAVA_BIN` to a Java 21 executable and `TLA_JAR` to an existing TLA+ Tools 1.7.4 jar. The runner checks the exact Lean build and jar digest shown in the [recorded results](results.json). It downloads nothing. Supply paths to the executables themselves.

```sh
python3 -B formal/replay.py --lean "$LEAN_BIN" --java "$JAVA_BIN" --tla-jar "$TLA_JAR"
```

The runner uses a temporary directory, checks the expected errors and final counterexample states, and prints a machine-readable receipt. A successful run reproduces `formal/results.json`. These external tool runs are separate from the design bundle's standard-library replay.
