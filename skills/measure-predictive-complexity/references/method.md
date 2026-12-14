# Predictive classes for finite observation windows

The [problem](../examples/problem.json) contains exactly `system` and `claim`. The system has these fields.

| Field | Contract |
|---|---|
| `version`, `kind` | Integer 1 and `source` |
| `initial` | Distribution over n hidden states indexed from zero, with 1 ≤ n ≤ 4 |
| `transition[i][j]` | Probability of moving from i to j in one tick, in an n by n matrix |
| `symbols[i]` | One deterministic output per state, an integer from 0 through 255. Labels may repeat |
| `history`, `horizon` | Number of past and future symbols respectively, each an integer from 1 through 8 |

Use exact integers or fraction strings such as `"1/3"` with a positive denominator and at most 32 digits per part. The initial vector and each transition row must be nonnegative and sum to one. The first state is drawn from `initial` and emits before the first transition. No stationarity assumption or warmup applies.

Claim only `classes`, a positive integer. Supply only `{"recompute":true}` as [evidence](../examples/evidence.json). This requests a fresh calculation from the frozen model. A matching count is `verified` and a different count is `refuted`. An invalid input gives a diagnostic and exit code 2.

## How the count is decided

Write L for the sum of the two lengths. The [checker](../scripts/check.py) visits every length-L tuple of hidden states once. Its mass is the initial probability of the first state times the L − 1 successive transition probabilities. Split the emitted word into history h and continuation w. Add this mass to J(h,w), including every path that emits the same word.

For each positive row total P(h), form the ordered list of positive entries (w, J(h,w)/P(h)). Omitted entries are zero. Identical lists give identical forecasts for all words of the chosen horizon and hence for every shorter continuation by summation. The group index suffices to reconstruct the forecast. Any deterministic summary that merges two different lists would have to return two different probabilities for one continuation from the same summary. Thus the partition uses the fewest distinct summaries for exact prediction without side information.

Each item of `groups` reports its `histories`, the corresponding unconditional `history_probabilities` and the shared sparse `forecast`. Multiply a history mass by a forecast probability to recover the joint mass. The `witness` compares the first histories of the first two groups in lexicographic order. Its `probabilities` follow history order for the first separating `continuation`. A single class gives a null witness. Output probabilities are reduced rational strings.

## Work and arithmetic

The count of candidate paths is n^L, including impossible paths. Above 1,024 paths the check returns `unresolved` with the required count and limit before enumeration. For instance, three states with lengths 3 and 4 require 2,187 paths. A shorter window is a new question. A forward calculation over hidden states can check that same original question separately.

Within the cap there are at most 1,024 joint entries and at most 1,024 × (L − 1) path multiplications. Enumeration keeps the multiplicity of hidden paths explicit. A forward recursion can combine paths sooner by tracking the mass at each possible final state for every observed prefix.

All calculations use exact rational arithmetic. Let D be the product of the n + n² input probability denominators. Every path, joint and history mass is an integer multiple of 1/D^L between zero and one. Each reduced conditional numerator and denominator is therefore at most D^L. For n equal to 1, 2, 3 or 4, the largest admitted L is respectively 16, 10, 6 or 5. Even the loose bound of 32 × (n + n²) × L decimal digits is at most 3,200. Equality uses no rounding threshold. The result is conditional on the supplied source law and cannot establish its empirical adequacy.
