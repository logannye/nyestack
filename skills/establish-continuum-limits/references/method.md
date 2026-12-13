# From refinement estimates to a limit

## State the common problem

Choose a family of admissible refinement paths. On each branch \(b\) fix a sequence of physical resolutions tending to zero. Write \(x^b_n\in\mathbb R^d\) for the same list of real observables at level \(n\), in fixed units and the maximum norm. Include both real and imaginary parts when needed. Prove that the chosen paths and levels cover the intended claim. A result at spacings \(2^{-n}\) leaves every intermediate spacing open without a comparison estimate.

For changing state spaces specify the maps. For instance, smear each field against the same physical test function, include the cell volumes and field normalization, and compare the resulting numbers. Check direct transport against successive transports. If \(P_n\) maps level \(n\) to a common space and \(J_n\) transfers a state to the next level, split

\[
 \|P_{n+1}u_{n+1}-P_n u_n\|
 \le \|P_{n+1}u_{n+1}-P_{n+1}J_n u_n\|
     +\|P_{n+1}J_n u_n-P_n u_n\|.
\]

Control both terms, including any amplification. Fix the sector, physical volume, boundary conditions, clock and running parameters before attributing a difference to refinement. Keep evidence for that choice and for the maps with the family ID.

## Derive a bound before supplying it

Assume there are fixed \(A_i\ge0\) and \(0\le r<1\) such that for **every** branch, component and integer \(n\ge0\),

\[
 |x^b_{n+1,i}-x^b_{n,i}|\le A_i r^n.
\]

Take \(r^0=1\), including at zero. Bounds starting later require reindexing all levels and recomputing the constants. For \(m>n\) the triangle inequality and the [geometric sum](https://jirka.org/ra/html/sec_moreonseries.html) give

\[
 |x^b_{m,i}-x^b_{n,i}|\le\sum_{j=n}^{m-1} A_i r^j
 =T_i(n)-T_i(m),\qquad T_i(n)=A_i r^n/(1-r).
\]

For every positive tolerance choose one \(N\) with \(\max_i T_i(N)\) below it. The estimate works for all later pairs on every branch. By [completeness](https://www.jirka.org/ra/html/sec_metcompact.html) each branch has a unique limit \(L^b\). Sending \(m\) to infinity gives \(|L^b_i-x^b_{n,i}|\le T_i(n)\). Increments all equal to \(+A_i r^n\) attain this radius. A general summable majorant works with its own tail in this argument. The calculator handles the geometric case.

The [Lean model](Tail.lean) uses rational distances. `Tail.telescoping` assumes a ratio below one, zero diagonal, the triangle inequality and the step bound. `Tail.cauchy` also uses symmetry and nonnegative amplitude and ratio. In the Python calculation, `amplitudes[key] * scale` represents `Tail.radius`. Applying this model to rational readings requires the distance hypotheses at every level. The real completion argument, physical premises, interval propagation, parser and Python correspondence are separate obligations.

For the [example](../examples/example.json), start at \(x_0=0\) and iterate \(F(x)=(1+x^2)/4\). The interval \([0,1/2]\) maps into \([1/4,5/16]\). For any two points in the original interval \(|F(x)-F(y)|=|x-y||x+y|/4\le |x-y|/4\). The first step has size \(1/4\), so induction gives the supplied bound for all levels. The third reading is \(17/64\) and its remaining tail is \(1/48\). Independently the fixed point equation gives \(2-\sqrt{3}\) in the invariant interval. This scalar iteration illustrates the estimate. A physical model needs its own justification.

## Check the data

Use `python3 -IB scripts/limit.py examples/example.json` or pipe one UTF-8 JSON object into `python3 -IB scripts/limit.py -`. Keep the input within 131072 bytes. Use only these fields.

| Field | Meaning |
| --- | --- |
| `family` | ID binding all branches to the same comparison problem. Keep the definitions, units and evidence externally. |
| `observables` | List of 1–8 distinct component IDs. Every vector is an object keyed by the complete list. |
| Optional `increments` | Object with vector `A` of nonnegative amplitudes and scalar `r` in \([0,1)\). Omit when the all-level hypothesis is unavailable. |
| `branches` | List of 1–8 objects, each with unique `id` and a nonempty `samples` list. |
| Sample | Integer level `n` from 0 through 40, vector `values` and optional vector `errors` of nonnegative absolute radii. Levels strictly increase within each branch. Gaps are allowed. |

IDs match `[A-Za-z][A-Za-z0-9_.-]{0,47}`. Vector entries and `r` are JSON integers with up to 12 digits or strings matching `-?[0-9]{1,12}(/[1-9][0-9]{0,11})?`. Use `"-3/8"` for a fraction. Extra fields, duplicate keys, booleans, nulls, floating point and nonfinite values are invalid. Errors exit 2 with a diagnostic on stderr. Correct the indicated field and rerun. Exit 0 returns a JSON analysis even for a conflict. Record `input_sha256` over the original bytes, the input and tool revision.

Omitting errors asserts exact readings. Otherwise enter, for example, `{"n":2,"values":{"x":"17/64"},"errors":{"x":"1/128"}}`. Require simultaneous coverage across all readings. Marginal confidence intervals alone give no such assurance. The program works with closed boxes. Any additional joint constraints may narrow them or rule out an apparently compatible path.

## Distinguish feasibility from agreement

For each component start with the first observation interval \(I_n=[v_n-e_n,v_n+e_n]\). At the next sampled level \(m\), widen the reachable interval at \(n\) on each side by \(T(n)-T(m)\), then intersect with \(I_m\). Every feasible value survives by telescoping. Conversely, any displacement within that radius can be spread over the skipped steps in proportion to their allowances. For zero total allowance the displacement must vanish. A constant prefix fills any gap before the first reading. Induction therefore gives exactly the reachable intervals for the stated box constraints.

Widen the final reachable interval by its remaining tail. This equals the intersection of all observation intervals widened by their own tails. Indeed, each lower endpoint is a maximum over earlier lower endpoints transported down by the cumulative allowance. The upper endpoint is the corresponding minimum. Each extremum survives until displaced by a tighter bound. This argument requires a nonempty reachable interval at **every** step.

With \(S\) samples in total and largest index \(M\), the pass uses \(O(Sd+S\log(M+2))\) arithmetic operations including powering and \(O(Sd)\) storage including parsed readings. A direct reference compares every pair within each branch, potentially quadratic in \(S\). Arithmetic counts omit integer bit costs. With \(r=p/q\), an endpoint comes from one observation, its error and its tail. A common denominator divides the product of the three input denominators for the value, error and amplitude times \(q^{40}(q-p)\). Thus it has at most 528 digits. Multiplying by the endpoint magnitude below \(2\cdot10^{24}\) still gives fewer than 554 digits. The program uses exact rationals throughout and prints reduced strings. Output is bounded by eight branches of eight components plus a common box or a first conflict.

- `inconsistent_samples` identifies a branch, level, component and disjoint `allowed` and `observed` intervals. In the example replace \(17/64\) with \(1/3\). Its limit interval still overlaps the others, yet the move from \(1/4\) exceeds \(1/16\). Audit the index, conversion, errors and hypothesis before proceeding.
- `conditional_cauchy` gives one compatible branch. Inspect `last_n`, `last_tail` and `limit_box`. These enclosures concern the declared components on that branch. The checker cannot establish an increment law by sampling it.
- For several compatible branches, `disjoint_limits` reports a separating component and the two IDs with a strict gap. This excludes one common limit under the hypotheses. `conditional_same_limit` requires every branch box to be the same singleton.
- `inconclusive` with `missing_increment_bound` leaves the infinite tail open. Any finite prefix admits both constant and oscillating continuations. With `overlapping_limit_boxes` each branch is conditionally Cauchy. The `common_box` gives possible shared values. Even if it is a singleton, two larger boxes can just touch. For example, take \(A=1,r=0\) and level-zero values 0 and 2. The branches could both reach 1 or remain at 0 and 2. Prove a cross-branch estimate tending to zero or obtain tighter enclosures.

## Extend the conclusion carefully

- **Compactness.** In a metric space, [relative compactness](https://www.jirka.org/ra/html/sec_metcompact.html) supplies convergent subsequences. Alternating 0 and 1 gives two subsequential limits. To recover convergence show all cluster points agree. If convergence then failed, a subsequence staying a fixed distance from that point would have a convergent subsequence contradicting uniqueness.
- **Hierarchy.** For countably many tests, extract nested subsequences and take the diagonal. For further tests justify extension by density and uniform continuity estimates. Verify consistency across orders, positivity and any required locality and symmetry conditions for the whole hierarchy. A few convergent correlators leave these open.
- **Nontriviality.** Exhibit an observable separated from the trivial prediction in fixed normalization. For a zero prediction a strictly positive lower endpoint suffices. Separate this from an interaction claim, which needs a diagnostic distinguishing the proposed theory from the relevant free theory.
- **Order.** For positive integers \(n,m\), \(n/(n+m)\) has iterated limits 1 and 0 depending on the order. For refinement and volume limits, one sufficient route is convergence in \(n\) uniform in \(m\), with the \(m\)-limit existing for each fixed \(n\). Passing the uniform Cauchy bound to these latter limits makes them Cauchy too. The same uniform error then controls the joint limit by the triangle inequality. See [Lebl on swapping limits](https://jirka.org/ra/html/sec_swaplim.html). Recheck uniformity when a truncation changes with either parameter.
