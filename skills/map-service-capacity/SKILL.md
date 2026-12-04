---
name: map-service-capacity
description: Determine the traffic and request mix a service can sustain within user, resource and recovery objectives. Use for admission limits, provisioning or selecting a bottleneck to optimize.
---

# Map service capacity

Identify the decision, the service boundary and the user journeys that share its scarce resource. Use a staging system, a replay, or another environment authorized for the load. Record the artifact, topology, resource limits, data size and cache state. Agree on representative request classes, arrival patterns and the duration of a sustained run. Include an expensive or bursty class when it competes with interactive work.

Count an operation as useful when its result is correct, timely and complete from its caller's perspective. Set deadlines by class, budgets for errors, cost and peak resources, and a recovery criterion. A retry is extra load for the same logical operation. Keep rejected, timed-out, late, wrong and unresolved operations in the accounting. Distinguish the number offered from the number the service admitted.

1. Sweep several offered rates under the same request mix and resources. Record intended arrivals and actual sends against an independent clock. If the generator backs off during stalls, report the measured point and leave the requested point untested. Compare different mixes at the same total offered rate to expose contention.
2. For each point, report actual offered operations/s, correctly completed operations within deadline per second and per class, errors and timeouts, queue growth, peak resources and cost per useful operation. Measure the observation window and repeat near the decision boundary to estimate variation. A service can temporarily finish work faster than new work arrives while draining a backlog from an earlier run. Start each comparison from a declared state.
3. Rehearse the relevant burst or worker loss where authorized. Measure how long it takes to drain excess work **and** restore the user objective. Record whether the generator kept offering ordinary traffic during recovery and whether work was lost. A drained queue after discarding work does not establish recovery.

Return the tested curve and the highest sustainable **observed** point for each relevant mix and topology. Identify the first failed constraint, any unmeasured interval, and any extra headroom proposed for admission. If the evidence cannot separate candidate bottlenecks, name the next discriminating measurement. A small replay can select that measurement without establishing a safe production limit.
