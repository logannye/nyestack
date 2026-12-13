# From comparisons to a finite metric

## Derive the proposed readings

Consider three commuting yes/no observables on one four-dimensional system in the state \(I/4\). Pick four mutually orthogonal rank-one projectors summing to the identity. For each probe choose a set of these outcomes and answer yes on that set. Each outcome has probability \(1/4\) by the [projective measurement rule](https://quantum.cloud.ibm.com/learning/en/courses/general-formulation-of-quantum-information/general-measurements/formulations-of-measurements).

Define distance as twice the probability that the two answers disagree in this joint measurement. This choice fixes a unit. If A and C disagree, at least one disagrees with B. Taking probabilities gives the triangle inequality. Probes with identical responses almost surely would need to be identified as one point for strict positivity.

| Probe A | Probe B | Probe C | AB | BC | AC |
| --- | --- | --- | --- | --- | --- |
| {1} | {2} | {3} | 1 | 1 | 1 |
| {1} | {2} | {2,3,4} | 1 | 1 | 2 |

The numbers index outcomes. No spatial coordinates, graph of neighbors or tensor factors enter this comparison. Simultaneously conjugating the state and projectors by a unitary leaves the trace probabilities invariant. With just AB and BC released, both assignments fit. Knowing the full observable definitions or C's marginal would reveal additional information. The check below allows **all** metric completions. Realizability by this particular four-outcome construction is a stronger restriction.

Declare which information the reconstruction can access. Freeze the mapping, scale, labels, pair mask and tuning decisions before revealing any diagnostic values. A complete joint record can disclose AC even if its column is removed. Hold out independent records when testing prediction on future trials. Preserve source identifiers, access history and revisions. Reusing feedback to choose a new rule makes that run exploratory. The checker enforces disjoint pairs and separates computations. It cannot certify prior independence or the physical meaning of a distance.

## Run a check

Run `python3 -IB scripts/geometry.py examples/example.json` or pipe one UTF-8 JSON object into `python3 -IB scripts/geometry.py -` from the skill directory. Use the [example](../examples/example.json) as a template. The entire input may occupy at most 131072 bytes and has exactly three fields.

| Field | Required content |
| --- | --- |
| `vertices` | 1–24 distinct labels. Start with an ASCII letter and use up to 48 characters total from ASCII letters, digits, dots, underscores and hyphens. |
| `observed` | List of `[u, v, distance]` rows forming a connected undirected graph on these labels. One vertex needs no rows. |
| `held_out` | List of diagnostic rows of the same form. Use `[]` to freeze and inspect the bounds before adding diagnostics. |

Use distinct endpoints. Each unordered pair may appear at most once across both lists, giving at most 276 rows total. The diagonal is implicitly zero. Encode positive distances as JSON integers or strings such as `"2"` and `"3/8"`. Use 1–12 decimal digits per part, without signs, leading zeros or spaces. Fractions need a positive denominator. The tool rejects floating point, booleans, nonfinite values, duplicate keys and extra fields. Exit 2 identifies an input problem. For disconnected data, analyze each component separately or supply independent connecting observations. A held-out edge cannot provide connectivity.

Exit 0 reports a completed analysis, including negative findings. Save the original bytes, their `input_sha256` and the checker revision. The scope is `finite_labeled_metrics`. Output distances are reduced rational strings. All pair lists use lexicographic label order.

- `inconsistent` gives every shortened observed edge in `conflicts` with its value, shortest length and one witnessing path. Inspect the units, conversion and exactness of those readings. There is no metric to diagnose, so `missing`, `diagnostics`, `jointly_compatible` and `joint_conflicts` are null.
- `unique` means exactly one metric extends the observations, including when every pair was supplied. Otherwise a consistent graph gives `ambiguous`. For each unobserved pair, `missing` gives `lower`, `lower_attained`, `upper` and `forced`. The upper endpoint is always attained. These ranges stay fixed when the diagnostic list changes.
- `diagnostics` marks each held-out value `compatible` or `excluded` in isolation. Compare `forced` before claiming a prediction. A separate check on the union returns `jointly_compatible` and `joint_conflicts`. For no diagnostics this gives true and an empty list on consistent data.

For example, take AB = BC = CD = 1. Each of AC = 2 and AD = 1/2 is individually possible. Together AD and DC shorten AC to at most 3/2. Inspect the conflicting path before interpreting independent successes.

## Why the ranges are sharp

Fix the connected observed graph with positive weights \(w\). A completion is any real-valued symmetric metric on these labels agreeing with all observed weights. Let \(D\) be shortest-path distance using only observed edges. Every completion \(d\) satisfies \(d_{ij}\le D_{ij}\) by iterating the triangle inequality along paths. If an edge is shortened, no completion exists. Otherwise \(D\) itself is a completion. It is positive off the diagonal by finiteness and positive weights, symmetric by path reversal and triangular by concatenation. See also [Dovgoshey, Martio and Vuorinen on weighted graph metrization](https://arxiv.org/abs/1105.6167).

For a missing pair \(i,j\), take the maximum over **both orientations** of every observed edge and set

\[
L_{ij}=\max\left(0,\max_{(u,v)}(w_{uv}-D_{ui}-D_{jv})\right).
\]

Every completion obeys \(w_{uv}\le D_{ui}+d_{ij}+D_{jv}\). Hence the only possible values \(x=d_{ij}\) satisfy \(x>0\) and \(L_{ij}\le x\le D_{ij}\).

Conversely, add a single edge \(ij\) of any such length \(x\) and take shortest paths again. Positive lengths allow a shortest path to be simple. Between the new endpoints the direct edge realizes \(x\), since every old path costs at least \(D_{ij}\). Between the ends of an observed edge, an old path costs at least its weight. A new simple path uses the new edge once and costs at least \(D_{ui}+x+D_{jv}\) or its reverse, each at least the observed weight. Thus the new metric preserves every reading and attains \(x\).

This construction proves sharpness one pair at a time. Zero is only an infimum for distinct points. Any nonsingleton range yields two concrete completions by using its midpoint and upper endpoint. If every range is a singleton then every entry is determined.

Try adding CD = 1 and AD = 3 to the [three-point example](../examples/example.json), including D in `vertices`. Now AC and BD are both forced to 2. The held-out 1 is excluded. Replacing AD with 2 changes both ranges to \([1,2]\). A second control is to permute labels and reverse edge order. After undoing the permutation, the ranges and verdicts must agree. Tied witnessing paths may differ.

## Implementation and limits

`shortest` starts from the zero diagonal and observed weights. Each pass permits one additional vertex as an intermediate, comparing the prior route with the two segments through that vertex. Positive cycles cannot improve either segment through its own endpoint. After all passes every simple path is eligible. For a shortened edge, the witness follows neighbors whose edge weight plus remaining distance equals the current distance. Each step decreases it strictly. `bounds` subtracts the smaller of the two connecting sums, accounting for both orientations. `evaluate` computes these ranges before the separate joint check.

For \(n\) vertices, \(m\) observations, \(k\) missing pairs and \(c\) reported conflict paths across both checks, the work is \(O(n^3+mk+cn^2)\) operations after parsing. Each witness has at most \(n\) vertices with at most \(n\) neighbors scanned per step. Storage including output is \(O(n^2+cn)\). These counts omit bit costs. Python fractions use exact integer arithmetic. Each printed bound combines at most two simple paths and one input edge, at most 47 terms. A common denominator needs at most 564 digits and the absolute numerator at most 566. Measurement uncertainty needs a separate [numerical analysis](../../verify-numerics/SKILL.md). Rounding noisy readings to rationals can change the verdict.

Even a unique metric may have no Euclidean embedding. On a four-cycle with all sides 1 and both diagonals 2, B and D would both be the midpoint of AC, contradicting BD = 2. A symmetric distance also leaves time orientation unspecified. Inferring causal order or a Lorentzian spacetime requires further observations and hypotheses. If a starting lattice supplied neighbors or a Hamiltonian already encoded locality, identify what was supplied and seek independent tests of the proposed physical geometry.
