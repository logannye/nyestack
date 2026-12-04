---
name: monitor-assumptions
description: Turn environmental assumptions behind a verified software claim into explicit runtime checks and response instructions. Use when clock bounds, message age, isolation settings, or other operating conditions can change after deployment, or when an agreed product outcome needs follow-up after release.
---

# Monitor assumptions

Open the contract and its evidence. List the assumptions the environment must supply and the guarantees that depend on each. Prioritize assumptions that can change at runtime and would alter a decision if they failed.

1. For each assumption, write the predicate in observable terms. Specify units, scope, measurement source, collection cadence, acceptable delay, coverage and measurement uncertainty. A sampled signal supports a statement about samples. A proxy needs a documented relationship to the predicate. Record assumptions for which no adequate signal exists.
2. Classify observations as **within bound**, **breach**, or **unknown**. Missing, stale, imprecise or partial observations can leave the predicate unknown. Keep the time of first detection separate from the earliest possible affected time. Account for quiet periods, restarts and lost reporters before interpreting silence.
3. Define the response for each state and each dependent guarantee. Routes may include collecting fresh evidence, limiting affected operations, or using a previously validated fallback. Give an owner, recovery criterion and affected scope. Change production settings, page people or operate a fallback only under existing authorization.
4. In an authorized test environment, exercise one healthy case, one genuine violation and one reporting failure. Include a boundary case where measurement error straddles the threshold. Verify that the decision, affected scope and recovery behavior match the contract. Return the monitor definition, evidence from these checks, unobservable assumptions and residual risk.

For example, lease safety assumes absolute clock offset at most 100 ms on every writer. An offset estimate of 103 ± 6 ms leaves that writer's state unknown. At 120 ± 4 ms the bound is breached. A silent writer also yields unknown. In each case record which lease decisions have lost support. A breach alone does not establish that two leases actually overlapped.

## Follow a product hypothesis after release

When shipping aimed to change a user outcome, record the eligible population, exposure, intended outcome, observation window and comparison before interpreting telemetry. Follow the path from eligibility through adoption, attempted use and successful completion. Count errors, abandonment when measurable, and missing or delayed events separately. Give the denominator at each step. Check an instrumented journey against an independent record of the final state. A working deployment or higher adoption alone cannot establish improved completion.

Compare cohorts with comparable opportunities to use the feature. Describe selection, seasonality or concurrent releases that limit attribution. Return **supported**, **contradicted** or **inconclusive** for the product hypothesis at the observed scope, separately from the technical health verdict. Route a contradicted hypothesis back to work allocation with the affected users and evidence. For inconclusive results, identify the cheapest observation that could change the decision. Respect applicable privacy and contact permissions.
