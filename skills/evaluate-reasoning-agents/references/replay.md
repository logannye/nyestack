# Which answers did the agent deliver?

Run from the installed `evaluate-reasoning-agents` directory with Python 3.10 or newer. This local tool reads two small JSON files. It makes no model calls.

```sh
python3 -IB scripts/replay.py examples/plan.json
python3 -IB scripts/replay.py examples/plan.json examples/runs.json
```

The [four tasks](../examples/plan.json) each have two attempt slots in all four conditions. In the [recorded example](../examples/runs.json), changing both model and scaffold raises judge credit from two to four. Correct delivered answers stay at two. Look within each scaffold before attributing a gain.

| Model | Scaffold | First | Any | All | Delivered | Judge credit |
|---|---|---:|---:|---:|---:|---:|
| old | plain | 1 | 2 | 0 | 2 | 2 |
| new | plain | 1 | 2 | 0 | 2 | 2 |
| old | search | 2 | 3 | 1 | 3 | 3 |
| new | search | 2 | 4 | 1 | 2 | 4 |

In the last condition a correct option exists on every task. The selector discards it on t1 and t4. Both wrong choices receive credit. With search the new model loses t1 relative to the old one. Under the plain scaffold it gains t3 and loses t1. The observed interaction is −1 task, or −25 percentage points here. Four tasks cannot settle performance on new families.

## Prepare a separate study

- Freeze a version 1 plan with two distinct model IDs and two distinct scaffold IDs, each listed reference first. Bind those IDs to immutable configurations outside this tool. Supply a positive integer `k` and one independent exact answer label per task. Protect the plan and keys from the agents, selector and judge. Keep a separate record of resets, permitted information, sampling, tool effects, exclusions and resource budgets.
- The first command validates the plan and prints the SHA-256 of its **exact file bytes**. The controller records that digest before execution. A reformatted plan changes its digest. Restore the original bytes when matching an old study.
- Supply `plan_sha256` and `runs` in the record. Nest every model, scaffold and task by ID as in the example. Supply exactly k ordered outputs per task. A null slot means a documented failed attempt that counts against the budget. Missing evidence is unresolved. Do not fill gaps with failures or pad stopped runs.
- `selected` is the one-based position of the answer actually returned, or null for abstention. `judge` is the observed boolean credit on that return. This protocol scores abstention as false. An answer that the judge rejects can still match the key. Use UTF-8 JSON, unique keys and short ASCII IDs and labels beginning with a letter or digit, followed by letters, digits, dots, underscores or hyphens (128 characters total).

## Read the report

All results are counts. Divide correct and failed attempts by attempts per cell. Divide each other cell count by tasks per cell. First, any and all count tasks with a correct first slot, any correct slot and every slot correct. Compare delivered answers against the independent key. Model and scaffold changes list paired gains and losses moving from the first ID to the second. The interaction subtracts the model change on the first scaffold from that on the second.

Exit 0 with two files means the descriptive report was computed. With only a plan it means the plan was read. Exit 2 holds the calculation and identifies a repair. For example, if t4 is missing in one cell, recover its assignment and all original attempts before retrying.

This replay assumes trustworthy handling of the key and log. It cannot establish independence, detect unlogged attempts, validate judge provenance or verify side effects. A shared k alone cannot establish equal cost. Adaptive search needs its own estimand. Avoid using these counts as independent sampling probabilities for correlated attempts.
