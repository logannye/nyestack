# Matching and error transport

## Set physical units once

Use an isotropic spacing \(a>0\) in a fixed length unit and \(\hbar=c_{\rm ref}=1\). For a reading with mass dimension \(d\), the lattice number is \(a^d Q\). For instance a reference mass gives \(a=(aM)_{\rm measured}/M_{\rm ref}\). Using that same mass as a prediction is circular. Match independent ratios before comparing the residual observable. See [Sommer on scale setting](https://arxiv.org/abs/1401.3270).

If the temporal spacing differs, convert with the measured anisotropy before entering data. Justify that conversion and include its error. The checker assumes exact spacings and fully normalized numbers. For an uncertain scale retain the common nuisance parameter in an external joint analysis, or enter conservative physical enclosures as dimension-zero numbers in specified reference units. Do not treat point estimates or marginal confidence intervals as simultaneous bounds.

For gauge systems impose the chosen Gauss constraints on the state space and test that the Hamiltonian preserves it. Record the observable's sector map. Test a dynamical link and a fixed link separately. The [one-link example](../../engineering-mode/references/lattice-checks.md) gives an explicit witness for an invalid substitution. A truncated link space requires control of omitted transitions and of the constraint algebra at the truncation edge.

## Supply the finite table

Run `python3 -IB scripts/match.py examples/example.json` or pipe one JSON object into `python3 -IB scripts/match.py -`. Use the [sample](../examples/example.json) as a template. Freeze a manifest outside the table binding every run ID to its input, measurement definitions, calibration scheme, sector, normalizations and evidence. An identifier cannot verify the truth of its label.

| Field | Contract |
| --- | --- |
| `scheme` | Identifier for the family being tested. Change it when a boundary, vacuum convention, running prescription or other fixed assumption changes. |
| `targets` | 1–16 named quantities. Each has integer `dimension` from −8 to 8, a closed physical `window` and `role` of `fit` or `check`. Include a fit. |
| `levels` | 2–32 levels with strictly decreasing positive `a`. Each has 1–32 candidate `rows`. |
| Row | Globally unique `id`, `scheme`, `bare` dictionary of 1–16 exact parameters, `parents` and `values`. Record a reading for every target as a closed pair in lattice units or `null` for unknown. |
| `parents` | All allowed predecessor IDs at the immediately preceding level. Start with `[]`. An empty list later makes this row unreachable. Each link asserts compatibility of the entire transition, including running couplings. Encode any dependence on earlier history in distinct row IDs. |
| Optional `flow` | Nonnegative `initial` error bound, common `budget` and `steps` with one nonnegative `[gain, defect]` per transition. These bounds must apply to the reported path or uniformly to all allowed transitions. |

Use ASCII names starting with a letter, followed by letters, digits, dots, underscores or hyphens, at most 48 characters. Use integers or strings like `"-3/8"` with at most 12 digits per part and a positive denominator. Use UTF-8 up to 131072 bytes. Invalid input exits 2 with a diagnostic. Duplicate fields, extra keys, reversed intervals, floating point and booleans are errors. Exit 0 reports an analysis. Keep the input, `input_sha256` and tool revision together.

## Interpret selection separately from prediction

After dividing by \(a^d\), an enclosure inside the closed target window is sufficient. A disjoint interval excludes that row. Partial overlap and missing values remain unresolved. A row of the wrong scheme is always ineligible.

The program tracks two sets of reachable prefixes. A certain prefix uses only inside fit readings. A possible prefix tolerates overlap or missing fit data. Even a possible prefix need not have jointly realizable readings. Both sets require one complete path. At the first level keep each admissible row. Thereafter retain it exactly when at least one allowed parent survived. Induction on levels proves that the resulting sets are exactly the terminal rows for these two predicates. This uses the premise that each row carries all relevant history.

- `matched` gives the lexicographically first certain path by ID tuple. `checks_on_selected` evaluates the remaining observations there, even if they fail. Changing a check alone cannot change selection. Freeze IDs, roles, paths and targets before seeing diagnostic values. The program cannot audit the history of that choice.
- `excluded` means even the possible set is empty in **this finite graph**. Check `first_blocked_level` (zero-based) and the row trace for conflicts, missing edges or changes of scheme. The unsearched parameter space remains open.
- `inconclusive` gives a possible path only. Improve the joint enclosures or obtain missing readings. Equality at an endpoint counts as inside for a point observation.

For \(N\) rows, \(T\) targets, \(E\) links and \(J\) levels, the pass takes \(O(NT+(N+E)J)\) operations including prefix comparisons. Storage including the trace, input graph and copied prefixes is \(O(NT+E+NJ)\). These counts abstract from rational bit costs.

## Iterate a controlled estimate

Distinguish **refining the regulator at fixed physics** from **changing a physical scale**. For step scaling one can tune a renormalized coupling at size \(L\), measure at \(sL\) with the same bare parameters and spacing, and repeat the pair at finer spacings. The continuum step requires convergence of that matched pair. Iterating the step needs control along its orbit. A sequence of spacings by itself specifies no renormalization map.

Let the actual error after transition \(j\) obey \(e_{j+1}\le g_j e_j+d_j\) by a Lipschitz estimate and a local defect bound on the entire reachable domain. The optional flow record evaluates \(B_{j+1}=g_j B_j+d_j\) exactly in the stated order. From \(0\le e_0\le B_0\) induction gives

\[
 e_n\le B_0\prod_{j<n}g_j+\sum_{i<n}d_i\prod_{i<j<n}g_j .
\]

`flow.result` is sufficient when every bound including the initial one fits the budget. If the propagated bound exceeds it, improve the estimate or reduce the local error. The actual error might still vanish. This calculation leaves `result` for the calibration unchanged. For a claim requiring both, verify both results and the applicability of the supplied bounds.

A fixed gain 2 doubles a nonzero initial error allowance even with no defects. Summable defects alone do not cure this. Conversely, if \(g_j\le 1+b_j\) for nonnegative summable \(b_j\), every product is at most \(\exp(\sum b_j)\). Summable defects then give a uniform bound. To infer convergence of observables one still needs a Cauchy estimate or another limit argument. A bounded sequence can oscillate.
