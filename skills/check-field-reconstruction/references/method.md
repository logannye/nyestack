# What a negative reflected norm rules out

Fix one real scalar observable with the same spatial smearing at every time. Assume time translation invariance, reflection about zero acting by the scalar adjoint, and a real two-point function C in common units. For positive times tᵢ the separation from the reflected insertion at −tᵢ to the insertion at tⱼ is **tᵢ + tⱼ**. For a linear combination with coefficients zᵢ the proposed squared norm is

```text
Hᵢⱼ = C(tᵢ + tⱼ)
Q(z) = Σᵢⱼ conjugate(zᵢ) Hᵢⱼ zⱼ .
```

In a positive Hilbert space Q must be nonnegative for every z. Real coefficients suffice here because H is real symmetric and Q splits into the sum for the real and imaginary parts. On a lattice check that all chosen times are in the allowed half and the reflection plane gives exactly these sums. In the continuum justify sharp times by a limit of admissible smeared insertions, or supply the actual pairing of translated test functions. A distribution need not have point values. The caller owns this identification.

## Read and reproduce the result

The [example](../examples/example.json) uses C(2) = 1, C(3) = 3/4 and C(4) = 1/2. With z = (−3/4, 1), the value is 9/16 − 18/16 + 8/16 = −1/16. This rules out **any** positive inner product realizing those pairings exactly. Check the plane, smearing, signs and data provenance before attributing the violation to a model. A violation at one cutoff can disappear in a limit.

Changing C(4) to 9/16 makes H the outer product of (1, 3/4) with itself. The same z becomes null. On this span the quotient by the null space has dimension one. Even this passing table permits an extension with C(6) = −1, which fails as soon as time 3 is tested. The data leave further times undetermined.

For uncertain samples let each error at sum s be bounded simultaneously by ε(s). For a fixed returned vector, the absolute error in Q is at most Σᵢⱼ |zᵢ zⱼ| ε(tᵢ + tⱼ) by the triangle inequality. An upper endpoint below zero confirms a violation under those bounds. An interval containing zero leaves this witness inconclusive. An exact rational encoding alone supplies no uncertainty bound.

## Supply a different table

Run `python3 -IB scripts/reflection.py FILE` from the skill directory or use `-` for standard input. Send one UTF-8 JSON object of at most 65,536 bytes with just these fields. Each key occurs once.

| Field | Accepted values |
| --- | --- |
| `times` | 1–8 strictly increasing JSON integers from 1 through 1,000,000 in a fixed time unit |
| `correlator` | One entry for each distinct pair sum including doubles, with ordinary decimal keys and no leading zeros or extra entries |
| Each sample | JSON integer or decimal integer string, optionally a fraction string like `"-2/3"`. Use at most 18 ASCII digits per part, an optional minus on the numerator and a positive denominator without leading zeros. |

The sum keys make repeated separations share one value even for sparse times. Booleans, floating-point numbers, nonfinite tokens and duplicate keys are invalid. On exit 2, read standard error, correct the indicated field against the source and rerun. For example, times 1 and 4 need keys `"2"`, `"5"` and `"8"`. If C(5) is unavailable, record that gap. Testing only time 1 answers a smaller question.

On exit 0 the [checker](../scripts/reflection.py) writes one JSON object, including `scope` equal to `finite_scalar_reflection_form`, the ordered `times` and `input_sha256` of the original bytes. Read `result` for the verdict.

- `violated` includes rational strings for `witness` in the original time order and for `quadratic_form`. Recalculate Q from the table to verify the strict negative sign.
- `positive_semidefinite` includes integer `rank` and `nullity`. Zero is allowed, including the entirely null form.

## Why the finite test works

The algorithm starts with the coordinate basis and its Gram matrix H. After each elimination, the remaining block is the Gram matrix of the remaining transformed vectors. Earlier directions are orthogonal to this block. For the first remaining vector u with value p = Q(u), there are three cases.

1. If p < 0, u is a witness in original coordinates.
2. If p = 0, check every coupling b = ⟨u,v⟩ to a remaining vector v. A nonzero b gives Q(v − (Q(v)+1)u/(2b)) = −1. If every coupling vanishes, u contributes one null direction.
3. If p > 0, replace each v by v − ⟨u,v⟩u/p. The new vectors are orthogonal to u. Expanding their pairings gives the update Hⱼₖ ← Hⱼₖ − Hⱼᵢ Hᵢₖ / p on the remaining block.

These triangular changes of basis are invertible. Each step produces a witness or removes one dimension. At exhaustion the diagonal has only positive and zero entries, proving nonnegativity and giving the rank by counting positive pivots. The script recomputes any negative value against H. All operations use exact Python integers and fractions. This argument assumes the stated arithmetic semantics. The implementation tests are finite checks.

Checking all principal minors independently takes 2ⁿ − 1 determinants. Checking only leading ones can miss a violation. For example, adjoin a zero first row and column to the block with diagonal 1 and off-diagonal 2. All leading determinants vanish, yet (0, 1, −1) gives −2. Elimination uses O(n²) rational storage and O(n³) rational operations since each of n steps updates at most n² pairings and n² coordinates. Integer costs depend on the digits.

To bound the output, scale each original row by the product of its denominators. Every resulting integer has magnitude at most B = 10^(18n), so every minor has magnitude at most D = n! Bⁿ by determinant expansion. For the set P of positive pivots already removed, each remaining vector is its original coordinate vector corrected along P to be orthogonal to P. Cramer's rule gives coefficients with common denominator the scaled principal determinant on P and numerators bounded by D. Each residual pairing in row j is a bordered minor divided by that determinant and row j's scale, by block elimination. Both parts are bounded by D. In the zero-pivot case take b and Q(v) from the same row, so their denominators agree before reduction. The combination then has numerator and denominator bounded by 4D² per coefficient and value −1. At n ≤ 8 each part fits in 2,316 decimal digits, keeping the report below 65,536 bytes.

## Which claims survive beyond this table?

**Reconstruction.** For the neutral scalar theorem in four dimensions use the full normalized hierarchy S₀ = 1, S₁, S₂, … on the specified test spaces. Match Euclidean invariance including rotations that mix space and time, reflection positivity for all finite sequences of positive-time test functions including cross terms between orders, permutation symmetry and clustering. Supply the linear growth estimates across orders in E0′, or the alternative E0″, using the corrected [Osterwalder and Schrader II, §IV.1](https://doi.org/10.1007/BF01608978) with the [axiom definitions in part I, §3](https://doi.org/10.1007/BF01645738). These sufficient hypotheses yield the Wightman distributions with relativistic covariance, positivity, the spectrum condition and local commutativity. Constructing a Hilbert space by quotienting null vectors and completing the positive form covers just one step. Establish the hierarchy and its estimates in the claimed limit before invoking the theorem.

**Localization.** Identify physical operators, test regions and a common domain on which spacelike separated observables commute. If localization is approximate, specify the state class, commutator bound and how it varies with separation and cutoff. For gravity, check the dressing of each operator. In perturbation theory around flat spacetime, [Donnelly and Giddings](https://arxiv.org/abs/1607.01025) find long-range dressing for operators carrying nonzero Poincaré charges. Compact support of the original matter smearing alone cannot justify a local physical algebra in that setting.

**A common cone and Lorentz universality.** Consider two independent free modes with energies ωₐ(k) = √(mₐ² + cₐ² |k|²), mₐ > 0. At fixed momentum their kernels exp(−ωₐ(tᵢ + tⱼ))/(2ωₐ) are positive outer products for any positive speeds. Taking c₁ ≠ c₂ preserves these tests while giving distinct characteristic cones. One rescaling of time cannot make both speeds equal. Even a common outer bound on propagation leaves this difference possible. Check joint covariance, mixed correlation functions, spectral support and commutator support using one spacetime metric. A universality claim also needs a specified class of microscopic perturbations and control of the flow of all allowed Lorentz-breaking terms, including relative velocities and any required tuning. [Anber and Donoghue](https://arxiv.org/abs/1102.0789) exhibit model-dependent rates of approach to a shared speed. A finite scalar test establishes none of these limits.
