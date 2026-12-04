# How much verification work can the fleet share?

This executable exhibit asks when bounded reuse reduces the number of verifier slots needed to deliver decisions on time. It models the verification queue. It makes no claim about production throughput, agent token cost, human review time, or how many real services fit on a machine.

## Compare the same work

[The workload specification](workload.json) and its SHA-256 digest were written before the first run. Both arms receive identical arrivals over 120 simulated seconds. A fixed candidate mix needs an analysis check costing four worker-seconds, a protocol check costing twelve for three of every four tenant-local candidates, and an exact-candidate final binding costing two. All service times are illustrative. Both arms have 16 identical nonpreemptive worker slots, four tenants, a 32-candidate admission cap per tenant and the same service-based fair scheduler. Each candidate contributes at most two outstanding executable jobs. A denied offer stays held outside the verifier; it never silently counts as a fast success.

The baseline executes every applicable check freshly on every admitted candidate. The candidate-specific binding is always fresh in both arms. The optimized arm also charges one worker-second of planning per admission. Only its two repeatable checks can share an in-flight execution or use one of 32 successful cached results. The cache is cold and globally bounded. Trusted namespace, verifier kind, declared input shard and epoch must all match. This stands in for a fully verified hermetic key; real keys also need all relevant dependency, toolchain, policy, configuration and environment identities. The model assumes that matching results are authentic, reusable and correct. It does not demonstrate those assumptions.

A lost initial attempt for selected protocol inputs consumes its entire service budget before one retry can succeed. A retry belongs to the same logical candidate. The reset epoch in the churn cases prevents reuse across changing trusted inputs. These epochs model successive immutable candidate cohorts. Deployment-time revocation, supersession during execution and the ownership fence are separate protocol obligations. A candidate binding in this experiment checks a receipt set in memory, not the Git provider.

## Results

The useful result is a complete decision within 30 simulated seconds of the original offer. The table counts every offer. Each p95 is nearest-rank across **all offered candidates**, assigning infinite latency to held offers. The infinity symbol means too many offers were held to reach the percentile. Durations in the service column include work spent on late results. Equal useful counts do not imply equal expenditure.

| Frozen workload | Offers | Timely, fresh / shared | Held, fresh / shared | Offered p95 seconds, fresh / shared | Total worker-seconds, fresh / shared |
|---|---:|---:|---:|---:|---:|
| Small, unique | 12 | 12 / 12 | 0 / 0 | 14 / 15 | 216 / 228 |
| Mixed, slow | 60 | 60 / 60 | 0 / 0 | 26 / 27 | 984 / 948 |
| Mixed, medium | 180 | 32 / 173 | 0 / 0 | 84 / 30 | 2,760 / 2,000 |
| Mixed, fast | 360 | 12 / 40 | 188 / 68 | ∞ / ∞ | 2,616 / 2,668 |
| Large bursts | 768 | 0 / 4 | 584 / 500 | ∞ / ∞ | 2,880 / 2,628 |
| Hot tenant, changing inputs | 360 | 19 / 33 | 172 / 161 | ∞ / ∞ | 2,868 / 2,985 |
| Disjoint, changing inputs | 360 | 19 / 21 | 172 / 170 | ∞ / ∞ | 2,976 / 3,190 |
| Severe overload | 1,440 | 0 / 0 | 1,232 / 1,160 | ∞ / ∞ | 3,312 / 2,600 |

At the medium setting, 145 shared requests used a cached result. Both arms admitted all 180 candidates; the shared arm still missed seven deadlines. At the fast setting, the shared arm spent more total service while serving more work. Its 104 coalesced requests and 200 cache hits did not prevent 68 holds and 252 late decisions. In the small unique case, the extra planning step cost one second for each useful decision. With disjoint changing inputs the cache never helps. Its extra planning stage changes execution order, so a small shift in the deadline count must not be attributed to reuse.

**Fairness and overload.** Per-tenant useful and offered counts are in the [machine-readable results](results.json), together with actual retries, peak workers, cache entries, peak outstanding jobs and candidates, backlog at the observation boundary, and post-window drain time. In the hot-tenant shared run, the largest tenant met 13/225 deadlines and the others met 7/45, 7/45 and 6/45. A service-based fair queue and admission caps bound contention; they cannot guarantee a latency target. This simulator does not shorten the queue when a candidate misses its deadline. In a real queue, first determine whether completion still has value, whether a newer candidate supersedes it and whether other candidates subscribe to its work.

Draining admitted work after arrivals stop is **not** a recovery SLO or evidence of a sustainable rate. Infinite-latency holds, late decisions and incomplete observation preclude a claimed success at the overloaded settings. Before choosing production credits, measure actual service demand, shared-resource contention, verifier failure/retry rates, trust-isolated cache hit rates, per-tenant tails and receipt invalidation rates on consecutive requests. Check competing verifier resource classes, outages and restoration under continuing traffic. This deterministic finite trace has no statistical uncertainty estimate and assigns zero network, signing, database and cache-eviction latency outside the declared planning cost. Production concurrency is an empirical decision.

## Reproduce

Use Python 3.10 or newer from this directory. No dependencies, network or services are needed. The program checks the frozen workload digest before running. Results are deterministic. The loop uses one synthetic second per tick, independent of host execution speed.

```sh
python3 -B simulate.py | diff - results.json
python3 -B -m unittest -v test_capacity.py
```

The six tests cover a shared failed attempt and retry, cross-tenant and cross-epoch separation, missing and mismatched receipts, noisy-neighbor admission, the held-offer p95 boundary, and exact reproduction of the saved comparison. Accounting and hard resource bounds are also checked in all 16 runs. The harness deliberately keeps the full input trace and offline statistics in memory. Its in-process speed and memory footprint are not a distributed-service benchmark.

**Implementation decision.** Keep exactly one cheap binding for each candidate. Enable cross-candidate sharing only for verifiers with a demonstrated complete input closure and when the saved service outweighs scheduling, checking, storage and retention. Use the same trace and budgets to compare deadline-aware admission, mixed-pool reservations or giving completion work priority before standardizing any of them.
