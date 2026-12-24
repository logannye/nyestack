# Reuse a proof across tasks

A correct answer can lose its meaning when it crosses a boundary. For example, an agent that saves a result under a statement alone cannot tell whether the proof still uses the same ordered inputs. A prediction that preserves the next observation can erase the answer at the second step. Choose an observation first, then check that the receiving rule preserves it.

The [transfer catalog](proof-transfer.json) names the law, its receiving application, a counterexample and the premises for each question. The [proof library](foundations.md) provides the sources in a checkout and in each client.

| Question | Select | What a receiver must keep |
|---|---|---|
| Can a registry be checked in pieces? | `registry-split` | Disjoint entries and every earlier binding. Overlap can conceal a failed check. |
| Which calls still need work? | `pruning`, `schedule`, `attempts` | Exact ordered queries and answers, a current grant, the entire live return and each attempt's charge |
| Does this extension keep the old construction? | `leaf-extension`, `quadratic` | Fixed labels in the tree. In the recurrence, the polynomial identity and the initial condition. |
| Can I combine these blocks or updates? | `peak`, `volume` | Prefix order, the empty prefix and the correct side of the linear conservation equation |
| Is a partially observed distance determined? | `distance` | A common scale, path witnesses and both orientations of every observed edge. The unit chain admits two completions. |
| Is the representation enough for the future? | `forecast`, `response`, `distinguishing-counts` | Every continuation weight, response loss, exposure and background. The two-history detector must separate the predicted counts. |
| Do two quantities conflict? | `shared-error` | The common factors in the joint error model and the zero-variance case |
| Can a reconnect renew an expired opportunity? | `deadline` | The original deadline and consumed state across the full trace |
| What does a comparison measure? | `correction`, `unit-weights` | Both error directions on each task, the complete roster and its original weights. Even equal totals can conceal a task swap. |

```sh
LIB=skills/engineering-mode/scripts/proof_library.py
python3 -IB "$LIB" find --guide measure-predictive-complexity --have coherent-cylinders
python3 -IB "$LIB" show --sources forecast response distinguishing-counts
```

The examples prove statements about the specified models. They make no inference about sample quality, instrument behavior, physical timing or future workloads.

## Check a proposed restart

Use [proof_schedule.py](../scripts/proof_schedule.py) only for deterministic, effect-free calls. The owner supplies an immutable, already authorized view from a trusted source. A separate review establishes that all of its records belong to the stated view. The command has no journal connection, makes no calls and changes no budget. Its receipt is advice for that snapshot. The [Engine reader](engine-read.md) and the [project evidence checks](knowledge.md) still apply to every claimed answer.

An example has six proposed attempts. Two occurrences of one call have a complete, currently supported answer. A second call has a confirmed empty answer. Of the remaining three, one has no note, one has lost permission to reuse its note and one has a missing dependency. The retained positions are `[2,4,5]` in zero-based order. Earlier attempts cost 12 units and overhead costs 2. Adding 5, 11 and 13 gives 43. A cap of 42 holds the plan. A cap of 43 covers exactly the quoted amount. The public fixture is `example()` in the checkout's `tests/check_transfer.py`.

Use the [provider and tool approval procedure](foundations.md#inspect-and-replay). Supply the independent SHA-256 of the exact UTF-8 frame, the provider digest and the tool-pair digest. Accept only a successful invocation with the expected receipt and unchanged snapshot. A stale snapshot calls for a fresh check.

```sh
python3 -IB skills/engineering-mode/scripts/proof_schedule.py \
  --frame "$VIEW" --pin "$VIEW_PIN" --provider-pin "$PROVIDER" \
  --lean "$LEAN_BIN" --tool-pin "$TOOL_PIN" --trusted-local
```

### One input view

Use a JSON object of at most one MiB. Every name or pin below is an externally bound, lowercase SHA-256 digest. Ordered arguments and local references may repeat. Extra fields, duplicate keys, floats and unknown versions fail the check.

| Input | Meaning |
|---|---|
| `schema` | `nyestack.schedule/1` |
| `head`, `policy`, `reader`, `tariff` | Exact checkpoint, authority including purpose and current epoch, receiving identity and cost schedule |
| `grants` | At most 16 distinct calls approved for reuse at this cut |
| `live` | At most 32 distinct result rows with current complete proof support |
| `notes` | At most 16 records with `call` and `rows`. At most one complete response per call and eight rows in each. Supply `[]` only for a confirmed complete empty result. Omit an uncertain or incomplete note. |
| `attempts` | At most 512 prior charges, each with a unique `id`, integer `cost` and `outcome` from `open`, `failed`, `held`, `checked` or `abandoned`. Preserve every charge including retries. |
| `order` | At most 16 proposals with fresh distinct `id`, `call` and integer `cost` in the original order |
| `overhead`, `cap` | Remaining fixed cost and total ceiling, in the same tariff units as the past and proposed charges |

A call has `library`, `profile`, `procedure` and `arguments`. Bind the complete code and context, including all inputs relevant to the result. A row has `version`, `statement`, `term` and `earlier`. Both `arguments` and `earlier` are lists of up to eight names. A version must identify one exact row. All input amounts and the sum of prior charges are nonnegative integers below 2^63. Keep disclosure and invocation authority separate. A call that still needs work can also be prohibited.

### What is checked

The [schedule](Schedule.lean) compares each ordered name list, checks the grant and accounts for every row of a complete return. Its preservation theorem assumes that the authorized notes agree with the deterministic computation. The [accounting proof](AttemptBudget.lean) handles repeated delivery of one identity separately from a new retry. The input reader requires a reconciled ledger and assigns a new position to every proposed attempt.

The command assigns distinct local numbers to opaque names. It generates typed applications for the proposed positions, first call, cost and ceiling. Lean and the sibling kernel checker replay them in a fresh directory. The receipt binds the frame, provider, tools, source hashes and generated check. The formal guarantees begin at that numeric encoding. Correct JSON interpretation, faithful naming, current authority, completeness and price assignments are separate obligations. The command cannot establish faster discovery or change the installed strategy.

In a checkout, `python3 -IB tests/check_transfer.py --checkout --lean "$LEAN_BIN"` replays the catalog and checks the example, repeated calls, an empty queue, withdrawals, reordered arguments, a changed proof term, malformed inputs and deliberately incorrect proposed results.
