# Uniform estimates on a common family

For a nonempty family reaching arbitrarily small positive `a`, set `L = log(1/a)`. Write
`X ≲ Y` when there exist finite positive `K` and `a₀ < 1` such that **every** allowed member with `0 < a < a₀` satisfies `X ≤ K Y`. A lower estimate reverses this inequality and uses its own constant. Two directions give comparability `X ≍ Y`. State any dependence on fixed parameters.

Pointwise convergence can hide a moving peak. On `a = 1/n`, the function `n 1{k=n}` eventually vanishes for each fixed integer k, while its supremum grows. An estimate on even n and another on odd n may have no common member. Prove the overlap extends to zero before using both. A trajectory label records this obligation. It cannot establish existence, calibration, or interchange of limits.

## A shrinking normalization

Suppose a lattice observable has nonnegative numerator U, positive normalization C and a selected component `0 < Cplus ≤ C`. Assume `C/Cplus` is bounded uniformly. Multiplying these inequalities shows that `U/Cplus² = O(1)` is equivalent to `U = O(C²)`. Obtaining this equivalent form leaves the numerator estimate open.

The [example](../examples/example.json) assumes the additional benchmark `C ≍ a⁶`. A theory of the observable must justify that benchmark separately. The known estimate `U ≲ a² C` yields `U ≲ a⁸`. The denominator is comparable to `a¹²`, so the upper estimate for the ratio is `a⁻⁴`. Both `U = a⁸` and `U = a¹²` satisfy the premise when `Cplus = C = a⁶`. Only the first gives divergence. These scalar witnesses test the inference. They may be unrealizable in a particular model.

Try changing the upper pair on U from `[2,0]` to `[6,0]` under a separately proved improvement. This suffices. Keeping `[2,0]` and supplying the matching lower pair instead refutes boundedness conditionally. An upper pair of `[6,1]` leaves a logarithmic gap.

## Ways to recover a factor

- **Localize the norm.** If `U = ‖Tv‖²`, seek `‖Tv‖ ≲ C` on the prepared unit vector. For `T = diag(C,1)` and `v = (1,0)`, the global norm stays one as C vanishes. Project onto the relevant sector and bound leakage in the same units. Verify any spectral weight separately. Preserve domains and source normalization through both estimates.
- **Control normalized errors.** For an approximation D to a positive denominator B, prove `|D−B| ≤ η B` uniformly with fixed `η < 1`. Then `D ≥ (1−η)B`. Absolute error tending to zero permits `D = 0` when B vanishes. For a squared denominator budget numerator errors at order `B²`.
- **Count the terms.** A sum of at most `K a⁻ᵈ` terms of size `O(aᵖ)` is `O(aᵖ⁻ᵈ)` given a common constant. Split exceptional indices and multiply their actual count by their worst bound. For a recurrence `x[j+1] ≤ (1+e[j])x[j] + r[j]` with nonnegative terms, iteration gives `x[n] ≤ exp(Σe)(x[0]+Σr)`. Check both sums uniformly in the final scale.
- **Exploit cancellation before absolute values.** Two terms of size one may sum to zero or two. Prove a difference identity, orthogonality or a remainder estimate first. Enter the improved combined estimate as a new premise, with its proof attached to the analysis.

## When the power count stops short

Choose the mechanism from the first failed step. Give the hypotheses that make the move legal.

- **A moving peak.** Suppose functions on a common compact metric space have the same modulus of continuity and are eventually bounded at each point. Fix a radius for which every oscillation is at most one. Cover by finitely many balls of that radius, take the largest center bound and the smallest validity threshold, then add one. For uniform convergence to zero, repeat with oscillation at most half the requested error and suitably small center values. On changing spaces first build a comparison on a common domain. If only compact subsets are covered, control the tail separately.
- **Mass in rare configurations.** With probability laws μₐ and a normalized magnitude Xₐ, a uniform pth moment bound M for p > 1 gives ∫_E |Xₐ| dμₐ ≤ M^(1/p) μₐ(E)^(1−1/p) by Hölder. The moment must be for the normalized variable. A spike of height 1/a on a set of probability a keeps integral one. Probability alone cannot discard this set. To pass to a limit, also justify convergence on the retained part.
- **A borderline sum.** If the contribution from shell j is at most K 2^(−sj) for 0 ≤ j ≤ floor(log₂(1/a)), geometric summation yields O(1) for fixed s > 0, O(log(1/a)) for s = 0 and O(a^s) for fixed s < 0. A positive s depending on a can still lose the uniform constant through 1/(1−2^(−s)). Check cutoff dependence in the shell bound itself.
- **Two opposing errors.** To bound A r^α + B a^β r^(−γ) for fixed positive A, B, α, β, γ, try r = a^(β/(α+γ)). Both terms then have power αβ/(α+γ). If the proof also needs a ≤ r ≤ 1, the choice fails when β > α+γ. Re-evaluate the best admissible endpoint and show its error in units of the desired signal.
- **Norm conversion.** On a grid with cell volume a^d, the ordinary ℓ² norm is a^(−d/2) times the volume-weighted norm. Check weights, domain, boundary conditions and dimension in any interpolation or Sobolev estimate. A fixed-domain embedding cannot silently absorb a growing region or a shrinking collar.

Keep analytic arguments like these outside the finite arithmetic trace. Enter their conclusions as uniform premises only after verifying the assumptions for the family in question.

## Calculator contract

Pass one UTF-8 JSON file or `-` for stdin. The only root keys are `family`, ordered `steps`, and `goal` with fields `id` and `upper`. Each step has a unique `id` and an `op`. References name earlier steps. Names use 1–64 ASCII letters, digits, dots, slashes, underscores or hyphens, beginning with a letter or digit.

A pair `[p,q]` denotes `a^p L^q`. Supply both entries as integers or exact strings like `"-1/2"`, with a positive denominator and up to 20 decimal digits per part. Smaller p dominates growth, then larger q at equal p. This follows by setting `a = exp(−t)`, since an exponential beats any fixed power of t. All quantities are nonnegative magnitudes.

| Operation | Additional fields and rule |
| --- | --- |
| `given` | Require `family`, boolean `uniform`, and at least one of `upper`, `lower`. With optional `relative_to`, multiply each declared rate by that step's quantity. Otherwise use the rate directly. |
| `product` | `args` lists 2–32 factors. Add exponents independently for each known direction. |
| `sum` | `args` lists 2–32 nonnegative terms. Upper needs every term and takes the largest rate. Any term supplies a lower bound, so use the largest known lower rate. |
| `signed_sum` | `args` lists 2–32 magnitudes. Bound the absolute value of a sum with unknown signs by the triangle inequality. Drop the lower direction. |
| `power` | `arg` names the base. Multiply both rates by the rational `exponent`, exchanging directions for a negative exponent. Require a positive lower rate for all nonpositive exponents, including zero. |
| `ratio` | `args` lists numerator then denominator. Require a positive denominator lower rate. Subtract its exponents from the numerator upper pair. A lower estimate uses numerator lower and denominator upper. |

Only declared uniform premises on the same family can contribute. Mismatches, nonuniform premises and unsafe divisions block dependent steps. The trace retains direct dependencies and uses `null` for unknown directions. Finite compositions preserve uniform constants by taking a common threshold. A growing number of factors requires a separate argument.

Read `result` even on exit 0. A sufficient upper rate gives `sufficient`. A lower rate strictly outgrowing the target gives `refuted`. Both depend on the supplied premises. Otherwise `inconclusive` gives a first obstruction and a proposed repair. For an insufficient upper rate, `shortfall = [d,h]` means multiplying that estimate by `a^d L^(−h)` would exactly match the target.

The diagnostic follows one dependency path, holding sibling rates fixed. Check every offending summand. A suggested rate is a proof obligation. Correlations and repeated symbols can improve the answer, even for `X/X` when X has loose bounds. Check positivity and simplify such identities separately. The tool does no symbolic cancellation or proof search.

Malformed input exits 2 with a location and repair on stderr. Limits are 131072 bytes, 128 steps, eight nesting levels and 1024 bits per working exponent numerator or denominator. Processing visits each listed dependency a bounded number of times and stores the derivation once.
