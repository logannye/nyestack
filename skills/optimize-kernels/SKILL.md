---
name: optimize-kernels
description: Optimize a profiled hot loop or device kernel through data layout, vectorization, batching or memory traffic. Preserve the reference behavior, partial vectors and fallback paths.
---

# Optimize the limiting computation

Locate the hot operation in a representative profile and establish how much of the caller's budget it consumes. If a different algorithm removes the work, use `design-algorithms` first. For a design without a profile, give the smallest experiment that could refute the bottleneck hypothesis. Avoid claiming a gain from a proposed transformation.

## Test one mechanism at a time

1. Estimate useful operations, bytes moved at the suspected bottleneck, working set and allocations per completed result. Include layout conversion, copies, synchronization and transfers. A change that reduces arithmetic may leave the limiting memory traffic untouched.
2. Keep a simple independent implementation. Freeze workload, target features, flags, precision and dispatch policy. Choose a change and predict a discriminating signal. For instance, tiling should reduce repeated traffic for working sets exceeding a cache. Check the target code path actually ran. Measure separately if profiling distorts timing.
3. Exercise empty, short, exact-width, partial and mixed batches. Include supported misalignment, overlap and boundary values. Compare all outputs and observable effects with the reference on both optimized and forced fallback paths. A correct tail still needs safe loads and stores. Use `verify-memory-safety` for buffer validity, `verify-numerics` for precision changes and `check-refinement` for replacement semantics.
4. Use `measure-performance` for the end-to-end comparison. Include data preparation, queueing, device completion and result transfer. Pair runs at equivalent offered load and count correct completions, errors and timeouts. Interleave builds, separate tuning from confirmation and preserve inconclusive results. Respect project execution boundaries for native builds.

Return the limiting mechanism, independent comparison, observed dispatch and target, workload, impact on completed operations and criterion for retaining or reverting the path.

## Rehearse the integer kernel check

Install this skill, `engineering-mode` and `compose-guarantees` side by side from the same release.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" optimize-kernels
```

The [checker](scripts/check.py) exercises a **synthetic** fixed-work comparison. Policy pins a `reference` array of signed 64-bit outputs with at least one full vector and a partial tail, vector `width`, `workload_sha256`, `calls` per run, number of `pairs` and `min_saving_bps` (basis points of baseline time). Facts repeat the workload digest and include observed `fast` and `fallback` arrays and a `pairs` list. Each pair has a `baseline` and `candidate`, each with `offered`, `correct` and total elapsed `ns`. All planned calls must complete correctly and every pair must meet the time saving. The adverse case corrupts the tail. Obtain real observations independently. These checks alone cannot establish dispatch identity, statistical confidence or a production speedup.
