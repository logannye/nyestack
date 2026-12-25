# NyeStack swarm verification design

The installed [verification gate](../../skills/engineering-mode/references/verification-gate.md) describes what the CLI supports today. The multi-worker scheduler, remote enforcement and production rollout proposals below need separate implementation and qualification.

Start with the [decision and implementation RFC](DESIGN.md). It specifies how a protected repository promise becomes a worker assignment, which checks run on the combined code, and who can turn a result into a merge or release decision.

For the feature map, runtime driver, formal proof obligations and deployment-stage gates, read the [verification recommendations](VERIFICATION.md).

**Three decisions matter most.** Discover the real writers of protected state. Require fresh authorization for the exact code *and* obligations. Budget verification separately from code generation. The reference material includes the cases where pooling work saves little or nothing.

| Exhibit | What you can inspect or run |
|---|---|
| [Public CLI journey](runtime/README.md) | Drive the checked-out lint and handoff commands through a real Git worktree. An independent observer challenges a no-op checker and two stale submissions. |
| [TLA+ model and Lean theorem](formal/README.md) | Check that making a plan stricter on unchanged code invalidates a stale acceptance. Includes three broken model variants, three broken predicate variants and a reachable successful path. |
| [Source planner](planner/plan.py) | Two isolated changes together create a previously unauthorized writer. Plain-text edits stay on the baseline; the integrator can assign an entire guarantee from a newly discovered risk. |
| [Protocol model and SQL schedules](model/README.md) | Bounded state exploration, four deliberately broken variants, concurrent SQLite connections, and a stronger plan on identical code. |
| [Capacity report](capacity/README.md) | Fixed fresh-check and shared-check policies on eight frozen synthetic arrival patterns. |
| [Rosalind qualification plan](rosalind/pilot.md) | Real wheel producers, three platforms, two Python versions, a synthetic artifact handoff with independent expected outcomes, and criteria for promoting or rejecting a new assurance gate. |

Run from this directory in a Git checkout of NyeStack with Python 3.10 or later, the standard library, and a SQLite build with file-backed WAL support.

```sh
python3 -B verify.py
python3 -B planner/bench.py
```

The first command drives the actual lint and handoff CLI at the checked-out commit and replays the standard-library fixtures. The second measures the local host, so elapsed times will vary. Neither needs network access or Rust compilation.

Two optional replays check the original historical product and pinned formal tools. Set `NYESTACK` to a trusted checkout at `cd61f3377ea55f6cce6268ab88408a3489d4795d`. Set `LEAN_BIN`, `JAVA_BIN` and `TLA_JAR` as described in the [formal exhibit](formal/README.md). These commands write their temporary fixtures outside the target repository and download nothing.

```sh
set -o pipefail
python3 -B runtime/replay.py --historical "$NYESTACK" | diff - runtime/results.json
python3 -B formal/replay.py --lean "$LEAN_BIN" --java "$JAVA_BIN" --tla-jar "$TLA_JAR" | diff - formal/results.json
```

The distributed service and prospective packaging gate have not been deployed.

## Reuse across tasks

From a trusted checkout, set `LEAN_BIN` to Lean 4.37.1 and `TLA_JAR` to the reviewed TLC 1.7.4 archive, with Java 21 on the path. Use these public rehearsals to inspect the positive result and the exact failure each boundary detects.

```sh
python3 -IB tests/check_gate_correspondence.py --lean "$LEAN_BIN"
python3 -IB tests/check_evidence_reuse.py --lean "$LEAN_BIN"
python3 -IB tests/check_math_consumer.py --lean "$LEAN_BIN"
python3 -IB tests/check_model_evidence.py --lean "$LEAN_BIN" --jar "$TLA_JAR"
python3 -B -m unittest discover -s tests -p test_reservation_service.py
python3 -B -m unittest discover -s tests -p test_domain_evidence.py
python3 -IB tests/check_output_profiles.py
```

* [Receipts](formal/Receipts.lean) characterizes acceptance after decoding. The production planner supplies unique obligation IDs, the checked issuer and a digest that includes the generation. The Python comparison covers 657 normalized combinations in addition to the original membership cases. Parsing, key custody, authenticated issuance, policy selection and publication remain separate checks.
* The [reservation contract](knowledge/policy.json) separates the single-step rule, its strict-boundary counterexample, the [batch proof](formal/Batch.lean) and the [installed adapter](../../skills/engineering-mode/scripts/reservations.py). The adapter uses unsigned 64-bit values, all-or-nothing updates and a separate journal. Partial rejection keeps the old balance. Repeated and zero requests are legitimate. The storage comparison is finite. The stale writer control demonstrates why the theorem about the pure function cannot justify a storage change.
* The [Ramsey plan](knowledge/ramsey/plan.json) needs the lower witness and either upper proof. The [counting route](formal/RamseyCounting.lean) bounds color changes by 36 while avoiding all triangles would require 40. The fan route retains the original, smaller axiom set. The counting proof uses propositional extensionality and quotient soundness. [A later task](formal/RamseyLarge.lean) proves the criterion for all natural orders. A replacement proof can establish the same statement while a module pinned to different bytes still needs replay.
* The network case reconstructs every two-step update schedule for both initial states. The triangle case checks all eight assignments. A coarser partition that merges target and non-target states cannot carry a hitting probability. Local facts with their own scope remain usable.
* The [synthetic custody record](knowledge/study-custody.json) supplies demonstration ticks, permissions, roster, attempts and feedback. It makes no historical timestamp claims. The [exhibit](knowledge/study-exhibit.json) reconstructs the four cases from [losses](../../skills/audit-paper-claims/examples/losses.json). Case-weighted loss fell 5%, equal-group weighting yielded no change and the one case in B worsened by 10%. The diagnostic missed its guard. Incomplete exposure records and one previously seen source exclude confirmation. Deleting one case measures sensitivity only.
* The journey case observes the current build and a disposable SQLite database. A separate ephemeral signer records a judgment with dissent. This exercises attribution and expiry without making a claim about actual user preferences, production health or launch authority.

See [the controller guide](../../skills/engineering-mode/references/knowledge.md) for exact formats. Every rehearsal here is public and informed. Keep these cases separate from independent evaluations.
