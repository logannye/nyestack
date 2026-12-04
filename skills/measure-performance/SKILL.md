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

When several workers investigate a slowdown, separate the mechanisms they test. For example, compare reduced storage reads with improved scheduling using the same correct artifact as baseline. Freeze the public workload, hardware, correctness oracle and per-candidate cost limit. Record each hypothesis, its predicted effect and a measurement that would refute it. Select on development data, then confirm the integrated candidate on the untouched workload at the same offered load. Account for accuracy, operational complexity and end-to-end cost. Keep the incumbent if no candidate delivers a material gain.

When the result will gate future changes, freeze an absolute product budget and a meaningful regression threshold versus a known-good build. Include the input set, offered load, resource limits and an independent correctness check. Run a realistic slowdown and a harmless change on comparable runners to measure detection and noise. A noisy or partial run stays inconclusive. Keep a short check on affected merge candidates and use a larger confirmation run when the short check cannot resolve the decision. Record who can approve a budget change separately from the candidate being measured.

A candidate can lower p99 among completed requests by dropping slow requests. Compare its completion and timeout rates at the same offered load before crediting the latency change.

Hand back the decision, observed effect and uncertainty, workload and accounting, bottleneck evidence, and a rerunnable command or run record. Qualify any result that only covers a local fixture or a single exploratory run.
