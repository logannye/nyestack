# Check a finite protocol with TLC

Use TLC when the dangerous outcome depends on a sequence of steps taken by different participants. Freeze the invariant, state bounds, failure choices and checker configuration before evaluating a proposed change. Record the model revision and the tool version. If symmetry, state constraints or fairness restrict the search, explain which behaviors they exclude. Distinguish exhaustive mode from random simulation. An interrupted search, a configured property that never ran, or a simulation without a failure leaves the exhaustive claim open.

## A worker resumes after losing its lease

[Lease.tla](tlc/Lease.tla) allows one worker to pause while another receives a newer grant. Any issued token can attempt a write. The observation captures the token and the current grant **at the instant of the commit**. A later grant leaves earlier successful writes valid. The [fenced configuration](tlc/Fenced.cfg) enables the token comparison. The [unfenced control](tlc/Unfenced.cfg) removes it.

With Java and the [TLA+ tools v1.7.4 release](https://github.com/tlaplus/tlaplus/releases/tag/v1.7.4), set `TLA_JAR` to the absolute path of its `tla2tools.jar`. From a scratch directory containing copies of the three files, run each check separately.

```sh
java -Xmx256m -XX:+UseParallelGC -jar "$TLA_JAR" -workers 1 -config Fenced.cfg Lease.tla
java -Xmx256m -XX:+UseParallelGC -jar "$TLA_JAR" -workers 1 -config Unfenced.cfg Lease.tla
```

TLC 2.19 on Java 21 explored five distinct states with an empty queue for the fenced case. The control must report a violation of `FreshAtCommit` with token 1 committing under grant 2. A parse error, timeout or other nonzero exit does not exercise the control. Preserve the diagnostic and the trace. The finite check covers two grant values, a single reassignment and atomic compare-and-write. It establishes no liveness or storage durability claim.

### Read the unfenced witness

The checker reports the following states. The operation column describes what to look for in an adapter. This example has no production adapter attached.

| State and transition | Actor | `current` | `write.token`, `write.grantAtCommit` | Corresponding operation and rule |
|---|---|---|---|---|
| 1 · `Init` | A holds 1 | 1 | 0, 0 | Read initial lease. No write yet. |
| 2 · `Reassign` | B takes 2 | 2 | 0, 0 | Replace the grant. A can still resume. |
| 3 · `Commit(1)` | A returns | 2 | 1, 2 | Accept A's write under B's grant. `FreshAtCommit` fails here. |

In the fenced model, `token = current` disables that last transition. It still permits B to commit token 2. A valid write by A **before** reassignment also stays valid because the observation keeps the grant at commit time.

In a real store, identify the successful conditional update and its transaction boundary. Replay the paused-old-writer schedule through the production adapter and check the final stored effect. If validation and writing occur in different transactions, split the model transition and explore the new interleaving. A passing replay is evidence for one execution. To claim an implementation refinement, provide the state mapping and an argument covering its actual transitions.

If completion is promised, model the corresponding temporal property and the delivery, restart and fairness assumptions it needs. Give an execution that can fulfill the promise. Confirm the assumptions still allow the failure schedule under study. Report progress separately from safety. See the [TLC reference](https://docs.tlapl.us/using:tlc:start) for execution modes and configuration.
