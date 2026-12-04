# Seven public fleet exercises

Give a worker one request, the accompanying files in its directory and the named [NyeStack skill](../../skills). Ask it to preserve the inputs and return its decision with supporting evidence. For the partition and workspace exercises, the worker can use the public CLI without opening its implementation or the replay checks. The three production tables describe independent staging rehearsals. They require no service or deployment.

| Skill | Exercise |
|---|---|
| `qualify-agent-workflows` | [Grade two installation workflows](qualify-agent-workflows/request.md) against saved native inventory receipts. No installation is required. |
| `partition-failures` | [Find distinct causes of one incorrect report](partition-failures/request.md) by substituting components against an accepted result. |
| `allocate-work` | [Choose an afternoon's work twice](allocate-work/request.md) using a reviewer budget, a runner budget and a changed deadline. |
| `isolate-workspaces` | [Choose a queue adapter and reconcile an interrupted worker](isolate-workspaces/request.md) using local simulated services. |
| `map-service-capacity` | [Estimate sustainable search traffic](map-service-capacity/request.md) for a specified mix of interactive requests and rebuilds. |
| `evaluate-canary` | [Decide the next exposure step](evaluate-canary/request.md) in three staged rollouts. |
| `rehearse-recovery` | [Assess two restores](rehearse-recovery/request.md) against acknowledged writes, callback receipts and elapsed time. |

## Rerun the executable examples

From the repository root, run the following with Python 3 and its standard library.

```sh
python3 -B examples/fleet/check.py
```

The command exits nonzero on an unexpected result, including a broken control. It checks all 16 component combinations, both workspace adapters and both visibility conditions for interrupted work. It uses temporary local JSON state and makes no network calls. For one configuration, run `python3 -B examples/fleet/partition-failures/run.py --candidate none`. Replacing `none` with `all` runs the known-bad candidate and should exit 1. For the workspace schedules alone, run `python3 -B examples/fleet/isolate-workspaces/replay.py`. Manual CLI verbs and the virtual clock are in the workspace request.

The remaining exercises are evidence-interpretation tasks. Reopen the request with its adjacent inputs and compare the response with the [assessor notes](answers.md). The cases, expected outcomes and replays are public teaching material. They do not constitute a held-out benchmark or establish fleet productivity or production readiness.
