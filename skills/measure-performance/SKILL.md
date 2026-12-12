---
name: measure-performance
description: Compare measured speed, throughput, resource use or cost, including saved results and tuning decisions. Check equivalent work, correctness, load and the claimed gain.
---

# Measure performance against a decision

Before collecting numbers, name the workload, user-visible metric, baseline, improvement large enough to matter, and budget for the comparison. Preserve the tested revisions, hardware, configuration, dependency versions, data distribution, and concurrency. Treat exploratory tuning and the final confirmation run as separate measurements.

## Run a comparable experiment

- Check representative outputs and consequential side effects on both versions. Confirm work finished inside the measured interval. Count offered, completed correctly, failed, rejected, and timed-out requests using clearly defined denominators. Account for retries separately when they change the load.
- Match the production conditions that affect the claim, including caches, batching and concurrency. Interleave or randomize the run order when practical. Check whether a load generator slows its offering rate as the system stalls. Record the realized load.
- For a tail-latency claim, retain the distribution, window, observation count, timeout policy, and variation between runs. Use enough comparable traffic to resolve the percentile and decision threshold. Mark insufficient precision as inconclusive.
- Profile separately when instrumentation distorts timing. Connect any local speedup to the end-to-end path. Include cost per successfully completed operation when a purchasing or hosting decision depends on it.

## Tune within a fixed budget

1. Reproduce the complaint. Check that the harness catches a known slowdown and tolerates an equivalent change. Resolve noise first. Freeze the harness, original build, workload, correctness oracle and resource limits. Set a target, time or cost cap and plateau rule before tuning.
2. Keep the best development build separate from the original. Try one mechanism per attempt. Give parallel workers distinct mechanisms with comparable budgets. In the existing log record the parent revision, prediction, what would refute it, measured change, useful completions, resource cost and keep or reject decision. Preserve failed results. Remove only your own discarded experimental edits.
3. Check the size of the effect. Removing a 10 ms stage from a 100 ms serial request leaves at least 90 ms with other stages fixed. A result of 92 ms fits. At 70 ms, check timing boundaries, omitted work, bytes moved, CPU per success and realized load. If contention or queueing changed, test that explanation separately. Use `map-service-capacity` for sustainable load.
4. Stop on target, cap or plateau. Freeze the selected combination and run the planned confirmation once against the original on an untouched mix. Keep the incumbent if correctness, cost or the material gain fails to hold. Retire the exposed mix from confirmation, even after failure.

## Guard a performance budget

When the result will gate future changes, freeze an absolute product budget and a meaningful regression threshold versus a known-good build. Include the input set, offered load, resource limits and an independent correctness check. Repeat the sensitivity controls on the runners that enforce the budget. A noisy or partial run stays inconclusive. Keep a short check on affected merge candidates and use a larger confirmation run when the short check cannot resolve the decision. Record who can approve a budget change separately from the candidate being measured.

A candidate can lower p99 among completed requests by dropping slow requests. Compare its completion and timeout rates at the same offered load before crediting the latency change.

Hand back the decision, observed effect and uncertainty, workload and accounting, bottleneck evidence, and a rerunnable command or run record. Qualify any result that only covers a local fixture or a single exploratory run.

Use `design-algorithms` to reduce the work and `optimize-kernels` for a measured hot loop. Recheck numeric decisions with `verify-numerics` when precision or evaluation order changes. A throughput gate must account for every offered operation, including rejections and timeouts.
