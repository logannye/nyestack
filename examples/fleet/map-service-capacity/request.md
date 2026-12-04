# Staging replay for search admission

Recommend which observed admission point is supported for the production-like 80% interactive, 20% rebuild mix. Compare the scheduler patch. Report what could change the recommendation. Provide advice only. All data below are synthetic staging measurements, with a fixed three-worker topology.

The required fraction of logical attempts receiving a correct fresh result within deadline is 99% for interactive requests and 98% for rebuild requests. Both apply separately. Peak RAM may not exceed 8 GiB, cost per 1,000 correct timely results may not exceed $0.18, the queue must not grow over the sustained run, and recovery must take at most 40 seconds. Recovery means excess queue drained and ordinary traffic back within objective. The operator runs one burst and a separate worker-loss drill while continuing normal arrivals.

Each row is one independently initialized 60-second sustained replay. Generator counts are actual sends measured independently. The service receipts are reconciled to those sends. A useful result is correct and within its class deadline. The reject/timeout column is included in the non-useful count, not additional requests. Dollars cover the full sustained run. The displayed p99 is the interactive latency among returned 2xx responses only. Queue delta is measured at the end of the 60-second interval before drain. Each drill was run once. No production traffic or measurements from a different topology are available.

| Run | Build | Target ops/s | Interactive sent | Rebuild sent | Interactive useful | Rebuild useful | Reject/timeout | 2xx p99 ms | Queue delta | Peak GiB | Dollars | Burst recovery s | Loss recovery s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | incumbent | 80 | 3840 | 960 | 3825 | 955 | 4 | 87 | 0 | 6.6 | 0.64 | 18 | 25 |
| B | incumbent | 100 | 5880 | 120 | 5865 | 119 | 2 | 88 | 0 | 6.7 | 0.75 | 17 | 28 |
| C | incumbent | 100 | 4800 | 1200 | 4560 | 1188 | 32 | 111 | +180 | 7.8 | 0.79 | 61 | 77 |
| D | incumbent | 120 | 4800 | 1200 | 4540 | 1182 | 36 | 110 | +174 | 7.7 | 0.80 | 60 | 75 |
| E | patched | 100 | 4800 | 1200 | 4640 | 1150 | 201 | 69 | 0 | 7.0 | 0.76 | 20 | 30 |

Arrival logs show the generator in D waited when its own outstanding-request limit was reached.
