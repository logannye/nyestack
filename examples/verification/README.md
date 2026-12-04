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
