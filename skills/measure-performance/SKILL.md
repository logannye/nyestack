---
name: measure-performance
description: Design and run a product-relevant performance comparison with correctness checks, workload accounting, and evidence for the claimed metric. Use for latency, throughput, resource, or cost decisions.
---

# Measure performance against a decision

Before collecting numbers, name the workload, user-visible metric, baseline, improvement large enough to matter, and budget for the comparison. Preserve the tested revisions, hardware, configuration, dependency versions, data distribution, and concurrency. Treat exploratory tuning and the final confirmation run as separate measurements.

## Run a comparable experiment

- Check representative outputs and consequential side effects on both versions. Confirm work finished inside the measured interval. Count offered, completed correctly, failed, rejected, and timed-out requests using clearly defined denominators. Account for retries separately when they change the load.
- Match the production conditions that affect the claim, including caches, batching and concurrency. Interleave or randomize the run order when practical. Check whether a load generator slows its offering rate as the system stalls. Record the realized load.
- For a tail-latency claim, retain the distribution, window, observation count, timeout policy, and variation between runs. Use enough comparable traffic to resolve the percentile and decision threshold. Mark insufficient precision as inconclusive.
- Profile separately when instrumentation distorts timing. Connect any local speedup to the end-to-end path. Include cost per successfully completed operation when a purchasing or hosting decision depends on it.

A candidate can lower p99 among completed requests by dropping slow requests. Compare its completion and timeout rates at the same offered load before crediting the latency change.

Hand back the decision, observed effect and uncertainty, workload and accounting, bottleneck evidence, and a rerunnable command or run record. Qualify any result that only covers a local fixture or a single exploratory run.
