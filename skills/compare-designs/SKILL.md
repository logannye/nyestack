---
name: compare-designs
description: Compare competing system designs or implementations on a shared workload before a consequential choice. Use when a prototype or independent evaluation can resolve a tradeoff at reasonable cost.
---

# Compare designs

State the decision and name its consequences for callers and maintainers. Include the current implementation or the simplest viable design as a candidate. For a cheap reversible choice, a pair of sketches and one discriminating example can suffice.

Before seeing results, agree on the workload, resource budget, and interpretation. Separate mandatory guarantees from preferences. A data-loss failure disqualifies a candidate even when it wins on throughput. Pick measurements that could actually change the choice and establish what would count as a meaningful difference.

Give candidates the same input, constraints, and opportunity to tune. Isolate their changes. Use independent reviewers or anonymous labels when they can reduce bias. Record any missing candidate, environment difference, unsupported feature, or measurement uncertainty before ranking results.

For parallel engineering experiments, assign each worker a distinct causal hypothesis, such as query plan, index layout or cache reuse. Ask what measurement would contradict it. Name the common incumbent, development workload and hardware in each brief. If the incumbent is missing, settle the baseline before ranking alternatives. Give the confirmation owner an unseen request mix and a separate reserve. Withhold those inputs and scores from builders until selection is frozen. Divide any shared tuning budget into comparable allowances including retries. For example, with 60 GPU-minutes available, reserve six for confirmation and give three candidates 18 each.

Confirm the integrated winner on the unseen mix against the incumbent. Check correctness, maintenance burden and end-to-end cost. If a simpler design has the same useful outcome within uncertainty, record that result.

Choose a candidate, keep the incumbent, or report an inconclusive comparison. Tie the decision to the evidence and say what new observation would reverse it. For a combination, name the base, each borrowed idea, the risk it adds and the assumption it inherits. Treat the combination as a fresh candidate. Repeat the common checks and test where its assumptions interact. For example, a longer retry window can outlast shorter deduplication retention. Replay a lost acknowledgment followed by a retry just after expiry and count durable effects.

For example, compare three queue designs on crash recovery, sustained throughput, and operator effort. A candidate that loses an acknowledged job fails the recovery guarantee. If the remaining challenger has a throughput gain smaller than observed run-to-run variation, retaining the incumbent is a valid outcome. Report the per-candidate evidence and any remaining reason to repeat the experiment.
