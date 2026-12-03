---
name: monitor-assumptions
description: Turn environmental assumptions behind a verified software claim into explicit runtime checks and response instructions. Use when clock bounds, message age, isolation settings, or other operating conditions can change after deployment.
---

# Monitor assumptions

Open the contract and its evidence. List the assumptions the environment must supply and the guarantees that depend on each. Prioritize assumptions that can change at runtime and would alter a decision if they failed.

1. For each assumption, write the predicate in observable terms. Specify units, scope, measurement source, collection cadence, acceptable delay, coverage and measurement uncertainty. A sampled signal supports a statement about samples. A proxy needs a documented relationship to the predicate. Record assumptions for which no adequate signal exists.
2. Classify observations as **within bound**, **breach**, or **unknown**. Missing, stale, imprecise or partial observations can leave the predicate unknown. Keep the time of first detection separate from the earliest possible affected time. Account for quiet periods, restarts and lost reporters before interpreting silence.
3. Define the response for each state and each dependent guarantee. Routes may include collecting fresh evidence, limiting affected operations, or using a previously validated fallback. Give an owner, recovery criterion and affected scope. Change production settings, page people or operate a fallback only under existing authorization.
4. In an authorized test environment, exercise one healthy case, one genuine violation and one reporting failure. Include a boundary case where measurement error straddles the threshold. Verify that the decision, affected scope and recovery behavior match the contract. Return the monitor definition, evidence from these checks, unobservable assumptions and residual risk.

For example, lease safety assumes absolute clock offset at most 100 ms on every writer. An offset estimate of 103 ± 6 ms leaves that writer's state unknown. At 120 ± 4 ms the bound is breached. A silent writer also yields unknown. In each case record which lease decisions have lost support. A breach alone does not establish that two leases actually overlapped.
