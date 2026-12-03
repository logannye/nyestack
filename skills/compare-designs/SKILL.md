---
name: compare-designs
description: Compare competing system designs or implementations on a shared workload before a consequential choice. Use when a prototype or independent evaluation can resolve a tradeoff at reasonable cost.
---

# Compare designs

State the decision and name its consequences for callers and maintainers. Include the current implementation or the simplest viable design as a candidate. For a cheap reversible choice, a pair of sketches and one discriminating example can suffice.

Before seeing results, agree on the workload, resource budget, and interpretation. Separate mandatory guarantees from preferences. A data-loss failure disqualifies a candidate even when it wins on throughput. Pick measurements that could actually change the choice and establish what would count as a meaningful difference.

Give candidates the same input, constraints, and opportunity to tune. Isolate their changes. Use independent reviewers or anonymous labels when they can reduce bias. Record any missing candidate, environment difference, unsupported feature, or measurement uncertainty before ranking results.

Choose a candidate, keep the incumbent, or report an inconclusive comparison. Tie the decision to the evidence and say what new observation would reverse it. If combining the best features of different candidates, run the synthesized artifact through the same acceptance checks.

For example, compare three queue designs on crash recovery, sustained throughput, and operator effort. A candidate that loses an acknowledged job fails the recovery guarantee. If the remaining challenger has a throughput gain smaller than observed run-to-run variation, retaining the incumbent is a valid outcome. Report the per-candidate evidence and any remaining reason to repeat the experiment.
