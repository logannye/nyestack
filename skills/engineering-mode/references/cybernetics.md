# Can this controller keep the system within limits?

A stable response can demand more control authority than the actuator has. Conversely, a safe set can contain an undamped oscillation. Start with the claim that would change the decision. Use only the relevant specialists.

| Decision | Executable check | Scope remaining |
|---|---|---|
| [Which plant fits?](../../identify-system-dynamics/references/method.md) | Solve for A and B, distinguish nonuniqueness, return observability and reachability ranks. | Noiseless full-state calibration in a fixed basis. Explain timing and uncertainty separately. |
| [Can any regulator work?](../../verify-regulation/references/method.md) | Find a strategy or obstruction using what observations reveal. | Finite adversarial game through a deadline, or one tick on listed linear cases and a control menu. |
| [Which law realizes the response?](../../design-feedback-control/references/method.md) | Solve the static gain equation, or check the frozen gain and strict nominal stability. | Exact discrete dynamics. Recheck after changing a gain, clock or signal. |
| [Will the bounds hold?](../../verify-robust-control/references/method.md) | Compute worst commands and successors over boxes and a convex family of plants. | All sampled times under the stated inputs, histories and timing. |

For existing dynamics with no feedback design decision, use [dynamical analysis](../../analyze-dynamical-systems/SKILL.md). For expected return from logged actions use [sequential evaluation](../../evaluate-sequential-decisions/SKILL.md). A legal action under a model may never have occurred in the log.

## Replay one system

Use a matching installation of the four specialists and engineering-mode. From the repository root run

```sh
dir=skills/engineering-mode
python3 -IB "$dir/scripts/science.py" loop "$dir/examples/loop.json" "$dir/examples/replay.json"
```

For a personal installation set `dir="$HOME/.agents/skills/engineering-mode"` or `dir="$HOME/.claude/skills/engineering-mode"`. For one question use the specialist name in place of `loop`, its own `examples/problem.json` and `examples/evidence.json`. All four use the [science runner](science.md) with the same digest pins, strict parsing and exit codes.

Freeze the [plan](../examples/loop.json) before allocating work. The [replay requests](../examples/replay.json) cause fresh computation from that plan. Each named result reports its actual conclusion. **Read the claim polarity.** A verified impossibility or a verified limit violation is a successful scientific check and a reason to redesign. No verdict authorizes deployment.

### A worked example

The scalar plant has x′ = (3/2)x + u + w, y = x + v, u = −y. Commands must have magnitude at most 3. The essential variable is x with |x| ≤ 2.

1. **Calibrate.** With w = 0 the record (x,u,x′) = (1,−1,1/2) gives only A−B = 1/2. The independent record (0,1,1) fixes B = 1 and hence A = 3/2. The second action is deliberately external to the controller.
2. **Distinguish.** At x = ±2 and v = 0 the menu {−2,2} permits the opposite command for each sign. Reversing it would take the system out of bounds. This finite result alone says nothing about intermediate states.
3. **Freeze the controller.** K = 1 gives exactly those commands at the two probes. With current measurement and zero errors, the nominal multiplier is 1/2. Check the gain again if a design search selects a different solution.
4. **Challenge the law.** At each tick permit any A between 3/2 and 7/4 with B = 1, |v| ≤ 1/8 and |w| ≤ 1/4. The calibration concerns the nominal plant. This additional uncertainty is an explicit assumption. Since x′ = (A−1)x − v + w, its peak magnitude is (3/4)·2 + 1/8 + 1/4 = 15/8. Commands peak at 17/8. The state and command margins are 1/8 and 7/8 respectively.

In a copy of the plan, reduce `system.action` to `[2]`. Calibration, the two probes and nominal decay still pass. The last check returns a concrete command violation. At x = 2 and v = 1/8 the requested command is −17/8. Clipping that command changes the dynamics. Check the actual actuator before transferring any result.

### Keep one history across reviewers

Place copies of `loop.json`, `replay.json` and the [study record](../examples/feedback-study.json) in a fresh directory. Using an absolute installed `dir`, save the successful output under a fresh name before inspecting its evidence dependencies.

```sh
python3 -IB "$dir/scripts/science.py" loop loop.json replay.json > report.json &&
python3 -IB "$dir/../audit-paper-claims/scripts/check_research.py" inspect feedback-study.json
```

The example starts unreviewed. Have an independent reviewer check the translation, actual measurements, admissible histories, references, actuator semantics and intended wording. A changed plan or report reopens the [recorded claim](../../audit-paper-claims/references/records.md). A new fingerprint alone cannot establish truth.

## Shared representation, version 1

Use a single question `{"system": ..., "claim": ...}` or a `loop` plan with exactly `version` 1, one `system` and 1–8 `checks`. Each check has a unique `id` following the [bundle rule](science.md#combine-results-across-workers), one of these four skill names as `skill`, and its own `claim`. The evidence object must have exactly those IDs. A check cannot replace the plan's system. Synthesize gains separately, then freeze K and use `"mode":"verify"` in the plan. Ordinary `bundle` remains available for comparing distinct models.

The runner returns a conjunction over the requested claims only. It never infers that a menu policy is the same as K, that rank implies feasible bounded control, or that a measured model covers all disturbances. Enroll the exact required roster and input hashes in the calling project. Review every change to the clock, physical meaning, units or sources even if the numeric file is unchanged.

Each result includes `system_sha256` over the UTF-8 JSON system with sorted keys, compact separators, no ASCII escaping and no trailing newline. Object order and whitespace disappear. Array order and exact input spellings such as 1 and "1" remain significant. The runner separately records the raw problem and evidence digests, `model_sha256` for the executed shared module, and the checker and runner hashes. A matching system digest does not compare the claim-specific data or code. Use an independently trusted, immutable installation.

### Discrete linear system

Use these exact fields. Dimensions n (state), m (control) and p (measurement) are each 1–6. Matrices are lists of rows. Each number uses the science runner's integer or fraction syntax. Magnitudes and the common denominator of the system after reduction are at most 10⁸. The same limits apply separately to each input vector or matrix in a claim.

| Field | Interpretation |
|---|---|
| `version`, `kind` | 1 and `"linear"` |
| `A`, `B` | n × n and n × m in x[t+1] = Ax[t] + Bu[t] + w[t] |
| `C`, `K` | p × n and m × p in y[t] = Cx[t] + v[t] and u[t] = −K y[t−delay] |
| `delay` | 0 for the current reading or 1 for the previous reading |
| `state`, `action` | n positive absolute state radii and m nonnegative absolute command limits |
| `noise`, `disturbance` | p nonnegative absolute measurement error and n nonnegative absolute process error radii |

Use deviations from a justified equilibrium and a fixed sampling period. Deliver the reading before selecting the command. Apply the command, then include the process error. At delay one the initial physical state and previous state may independently range over the state box. There is no saturation, hidden integrator or reference drift in this model. A transfer to a continuous plant needs a separate argument between ticks.

### Finite system

Only the regulation checker uses this variant. See its [worker allocation example](../../verify-regulation/examples/problem.json). Supply `version` 1, `kind` "finite", `observe` (1–16 integer labels in 0–15, one per state), `initial`, `safe` and `next`. The state indices start at zero. Each index list is a nonempty set without duplicates. There are 1–8 possible actions per state with the same numbering. Each `next[state][action]` lists every possible successor. Model a forbidden command by a transition to an unsafe state. An initial violation counts at time zero.

The controller sees its observation and past history. The environment chooses any listed successor after the command. Represent delays, memory outside the controller and restrictions on disturbance sequences explicitly in the state. [Model reachability](../../verify-computational-models/SKILL.md) is the separate route for a fully observed probability law.
