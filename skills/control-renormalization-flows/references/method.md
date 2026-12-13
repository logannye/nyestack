# Iterating a polynomial renormalization map

Use this check for **one autonomous map** \(F\) of finitely many real coupling coordinates. A centered box can describe deviations from a reference point. In that case expand the actual update for the deviations, including the constant offset. Keep the scale factor, units, normalization, direction of the step, coordinate order and evidence for any omitted terms with the input.

## Encode the map once

Run `python3 -IB scripts/flow.py examples/example.json` from the skill directory or send one JSON object to `python3 -IB scripts/flow.py -`. The [example](../examples/example.json) supplies the map and bounds. The checker derives both the image and the derivative estimates from those same coefficients, so a separately supplied gain cannot bypass a coupling.

| Field | Meaning |
| --- | --- |
| `radii` | A list of \(n\) positive radii \(R_i\), with \(1\le n\le8\). The closed box \(B\) consists of all \(x\) satisfying \(\lvert x_i\rvert\le R_i\). |
| `map` | A list of \(n\) rows in radii order. Each row holds up to 16 monomials. Use `[]` for a zero component. |
| Monomial | Exactly `coefficient` and `powers`. The term with coefficient \(c\) and powers \(a\) contributes \(c\prod_j x_j^{a_j}\) to its row. Supply \(n\) nonnegative JSON integer exponents with sum at most 8. All zeros give a constant. |
| Optional `defect` | A list of \(n\) nonnegative absolute bounds \(d_i\) on the additive error per step in each coordinate's units. Omission means every \(d_i=0\). |

Encode radii, coefficients and defects as JSON integers or strings matching `-?[0-9]{1,12}(/[1-9][0-9]{0,11})?`, for example `"-3/8"`. Every integer part has at most 12 digits. The denominator must be positive. Duplicate keys, extra fields, booleans, floating point, nonfinite numbers and nulls are invalid. Use UTF-8 up to 131072 bytes. A malformed input exits 2 with a diagnostic on standard error. For example, if `map[0][0].coefficient` fails for `0.25`, replace it with `"1/4"` and rerun.

Exit 0 returns JSON for every completed analysis. Keep `input_sha256` (SHA-256 of the raw input bytes), the original file and checker revision together. The scope is `finite_polynomial_box`. All numeric results are reduced rational strings.

## Read the box before the gain

For term \(k\) of row \(i\), write \(a=a_{ik}\) and set
\[
 m_{ik}=|c_{ik}|\prod_j R_j^{a_j},\qquad
 M_i=\sum_k m_{ik},\qquad
 L_i=\frac{1}{R_i}\sum_k \left(\sum_j a_j\right)m_{ik}.
\]
In `axes`, ordered like `radii`, `image_bound` gives \(M_i\), `exact_margin` gives \(R_i-M_i\), `perturbed_margin` gives \(R_i-M_i-d_i\), and `row_gain` gives \(L_i\).

For every \(x\in B\), the triangle inequality gives \(|F_i(x)|\le M_i\). Thus nonnegative exact margins suffice for `exact_invariant`. For every sequence
\(y_{t+1}=F(y_t)+r_t\)
with \(y_0\in B\) and \(|r_{t,i}|\le d_i\) whenever \(y_t\in B\), nonnegative perturbed margins imply \(y_{t+1}\in B\) by the same argument. Induction proves `perturbed_invariant` for all steps. Equality at a face is allowed.

Use \(\|x\|_R=\max_i |x_i|/R_i\). The derivative in column \(j\) of each term has magnitude at most \(a_j m_{ik}/R_j\), including zero when \(a_j=0\). In that norm its contribution to row \(i\) is weighted by \(R_j/R_i\). Summing the weighted bounds gives precisely \(L_i\), so the checker can sum degrees directly without constructing a Jacobian. Integrating along the segment between any two points in the convex box gives
\[
 \|F(x)-F(y)\|_R\le q\|x-y\|_R,\qquad q=\max_i L_i .
\]
`q` is the exact value of this sufficient bound. The optimal Lipschitz constant can be smaller. Both directions of coupling matter. For \(F(x,y)=(2y,2x)\) on the unit box, each diagonal derivative vanishes while the true gain is 2 along the diagonal \(x=y\). `contraction_bound` requires \(q<1\) strictly. A constant map outside the box has zero gain and still fails the self-map test.

## Separate exact convergence from stability

A nonempty closed box in this finite-dimensional norm is complete. Given `exact_invariant` and `contraction_bound`, the [Banach fixed point theorem, Theorem 8](https://ocw.mit.edu/courses/18-s190-introduction-to-metric-spaces-january-iap-2023/mit18_s190iap23_lec5.pdf#page=3) gives a unique \(x_*\in B\) with \(F(x_*)=x_*\). For every \(x_0\in B\), iteration contracts distance to \(x_*\) by at most \(q\) each step. These two checks together give `exact_convergence`.

When `perturbed_invariant` also holds, define
\[
 e_t=\|y_t-x_*\|_R,\qquad
 \delta=\max_i d_i/R_i,\qquad A=\frac{\delta}{1-q}.
\]
The triangle inequality gives \(e_{t+1}\le q e_t+\delta\). Subtract \(A=qA+\delta\) and iterate using \(q\ge0\) to get
\[
 e_t\le A+(e_0-A)q^t,\qquad \limsup_{t\to\infty} e_t\le A.
\]
`defect_norm` gives \(\delta\) and `distance_limsup_bound` gives \(A\). Multiply by \(R_i\) for an absolute bound in coordinate \(i\). This is an upper bound. Even a nonzero allowance permits zero actual error. Conversely, taking \(F=0\), \(R=1\), and alternating errors \(+1/4,-1/4\) gives a bounded orbit with no limit. A bound on the amplitude alone gives no Lipschitz estimate on a state-dependent error.

[Flow.lean](Flow.lean) gives the rational comparison argument in `Flow.fixed_envelope` and `Flow.transport`. Use `q` and `defect_norm` as the two rational constants. A rational majorant sequence can start at 2, the box diameter, and follow equality in the recurrence. It dominates the real distances by induction. For the example with zero initial state and zero error, `Flow.in_box` and `Flow.increments` address the rational orbit and its successive differences. The real limit, general polynomial estimates, input interpretation and Python implementation remain separate from those formal arguments.

| `result` | Decision and next step |
| --- | --- |
| `certified` | The exact orbit converges and the perturbed distance has the reported upper bound. Check that the claimed residual estimate holds uniformly throughout the box and at every step. |
| `exact_only` | Exact convergence holds. A negative perturbed margin leaves iteration with the stated errors unresolved. Reduce the actual defect or prove a sharper enclosure. |
| `inconclusive` | Check for a negative exact margin or a row gain at least one. A false flag means its sufficient test failed. Retain any successful invariance check. |

Only `certified` supplies a non-null distance bound. An inconclusive result cannot establish divergence. Equal powers are bounded term by term, so \(x-x\) gives gain 2 even though the update vanishes. Combine terms exactly and rerun. For a different box or choice of coordinates, recheck the initial states, residual bounds and physical interpretation.

## Try an expanding direction

```sh
python3 -IB scripts/flow.py - <<'JSON'
{"radii":["1/2"],"map":[[{"coefficient":2,"powers":[1]}]],"defect":["1/1000000"]}
JSON
```

Expect `inconclusive` with `q` equal to `"2"`. Here \(F(1/2)=1\) actually leaves the box. A single positive initial kick \(\epsilon\) from zero followed by exact doubling gives \(2^{t-1}\epsilon\) at step \(t\ge1\), up to exit. The unperturbed orbit starting at zero remains fixed.

For coarse graining, inspect the linearization in scaling directions, including operator mixing. A multiplier of modulus greater than one signals a relevant direction. Specify how to tune onto an invariant set and bound deviations from it. For marginal directions with multiplier of modulus one, inspect higher orders. Both \(x-x^3\) and \(x+x^3\) have derivative 1 at zero. The former decreases the magnitude of every \(0<|x|<1\) while the latter increases it. See [Tong on RG fixed points and scaling](https://www.damtp.cam.ac.uk/user/tong/sft/sfthtml/S3.html). The reported gain alone cannot classify those directions.

For infinitely many interactions, specify a complete space, a norm controlling locality or decay, the domain where the step exists, and uniform bounds on generated terms and their feedback. Control of the retained coordinates leaves the omitted tail open. For changing cutoffs, justify a common domain, norm comparisons, the contraction gap and the order of limits. A finite certificate alone leaves continuum existence and universality open.

## Work and output bounds

For \(T\) terms the checker reads \(nT\) exponents and uses \(O(n+nT)\) rational operations at bounded degree. Beyond the parsed input and output it stores \(O(n)\) numbers. Bit costs depend on the fractions. With \(H=10^{12}\), an image denominator divides the product of at most 16 coefficient denominators and the eighth powers of at most eight radius denominators, bounded by \(H^{80}\). Margins add at most two factors, and a row gain adds one. A row gain is at most \(128H^{10}\). For \(q<1\), the numerator and denominator of \(\delta/(1-q)\) are each bounded by \(H^{83}\). Thus each output fraction fits within 1200 digits per part and the report fits within 96 KiB.
