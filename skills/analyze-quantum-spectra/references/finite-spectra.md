# From a Hamiltonian to a measured weight

## Set up the observable

Let \(K=H-E_* I\ge0\) be self-adjoint. Work on the physical Hilbert space, after imposing constraints and quotienting null states. Use a sector only if its projection commutes with the spectral measure. For unbounded operators a formal commutator on a few test vectors may leave this open.

If \(v=O\Omega\), require \(\Omega\in D(O)\). Let \(P\) project onto the vacuum directions to remove and put \(w=(I-P)v\). Subtracting the expectation in a normalized vacuum removes the component along that vacuum. Other vectors in the kernel may survive. A strict lower bound \(E_*\) below the spectrum has no vacuum at that reference.

Write \(\mu(B)=\|1_B(K)w\|^2\), \(N=\|w\|^2\), and \(p=\mu([0,L])/N\) for \(N>0\). A point mass at \(L\) contributes to this closed window. A continuum can start at \(L\) with zero mass there. A gap in one channel allows lower levels in another. Even if the vector overlaps the lowest level for every cutoff, its normalized weight may tend to zero.

For example take energies 0, 1 and 3. The [first vector](../examples/example.json) is \((1,0,1)\). Removing the kernel gives \(N=1\), \(p=0\) at \(L=1\), and shifted resolvent \(1/4\) at shift one. The [second vector](../examples/visible.json) gives \(N=2\), \(p=1/2\) and shifted resolvent \(3/4\). Equal level counts permit both outcomes.

## Bounds and their directions

For \(w\in D(K^{1/2})\), the Rayleigh quotient \(r=\|K^{1/2}w\|^2/N\) bounds the spectral infimum from above. Integrating energy over the complement gives \(p\ge 1-r/L\) for \(L>0\). A large quotient leaves low weight possible. For a high component of squared norm \(1/100\) at energy 1000 and the rest at energy one, the mean exceeds ten while 99 percent lies at one.

For \(s>0\) write \(R=\langle w,(K+sI)^{-1}w\rangle\), \(q=sR/N\) and \(c=s/(s+L)\). On the band the integrand \(s/(s+E)\) lies between \(c\) and one. Outside it lies between zero and \(c\). Hence for \(L>0\)

\[
\max(0,(q-c)/(1-c))\ \le p\le\ \min(1,q/c).
\]

The same argument works for a measured heat expectation divided by \(N\), using \(c=e^{-tL}\), \(t>0\). Keep the time order of insertions. A correlator with two different vectors is generally a signed or complex measure. These probability inequalities require a positive measure.

For positive self-adjoint \(A\le B\) in form order, check \(D(B^{1/2})\subseteq D(A^{1/2})\) and the inequality on the smaller domain. The supremum over form vectors \(u\) of \(2\operatorname{Re}\langle w,u\rangle-\|A^{1/2}u\|^2-s\|u\|^2\) gives the shifted resolvent expectation by completing the square. Replacing \(A\) by \(B\) decreases this supremum. For a finite Hermitian block matrix with upper block \(D>0\), upper right block \(C\) and lower block \(F\), completing the same square gives positivity exactly when \(F-C^*D^{-1}C\ge0\). A singular \(D\ge0\) additionally needs \(\operatorname{ran}C\subseteq\operatorname{ran}D\) before using the inverse on its range.

**A failed heat comparison.** Take \(A=\operatorname{diag}(0,1)\) and \(B=A+uu^*\) with \(u=(1,1)\). For \(v=(1,-1)\), expand \(M=e^{-tA}-e^{-tB}\) at zero. The leading terms of \(u^*Mu,u^*Mv,v^*Mv\) are respectively \(4t,t^2,t^3/6\). The determinant in this pair starts at \(-t^4/3\), ruling out positive order for small positive times. The projectors below one half also have different one-dimensional ranges and cannot be ordered. Joint spectral calculus for strongly commuting operators would justify scalar comparisons.

## Run the finite calculation

From the skill directory use `python3 -IB scripts/spectrum.py examples/example.json` or pipe one JSON object to `python3 -IB scripts/spectrum.py -`. No third-party libraries are required.

| Field | Meaning |
| --- | --- |
| `hamiltonian` | Hermitian matrix in an orthonormal basis, dimension 1 through 8 |
| `vector` | Column amplitudes of the prepared vector before subtraction, in the same basis |
| `cutoff` | Nonnegative upper endpoint relative to the energy reference |
| `shift` | Strictly positive resolvent shift in the same units |
| `ground_energy` | Optional lower bound on the original energy, default zero. It may be strict |
| `vacuum` | Optional nonzero vector at the reference energy. Remove its complex span only. Omit to remove the whole kernel |
| `bits` | Optional integer 1 through 64, default 24 |

Use integers or strings such as `"-2/3"` with up to nine decimal digits per part and positive denominators. Represent a complex component by `[real, imaginary]`. The shifted matrix, vector and optional vacuum must each have a common reduced denominator below \(2^{64}\). Use UTF-8 up to 65,536 bytes. A duplicate key, extra field, decimal number, invalid shape or violated spectral premise fails with exit 2. Correct the named field and rerun. For example, replace `0.5` by `"1/2"` when that is the intended **exact** value. Preserve uncertainty from rounded experimental values separately.

For a degenerate vacuum try

```sh
echo '{"hamiltonian":[[0,0],[0,0]],"vector":[1,1],"vacuum":[1,0],"cutoff":0,"shift":1}' | python3 -IB scripts/spectrum.py -
```

One direction survives at energy zero with weight one. Omit `vacuum` and both directions disappear.

### Interpret the JSON

Exit zero means a finite computation completed. Record `input_sha256` for the exact bytes, the tool revision, units and how the input was produced.

- `eigenvalue_intervals` covers the **original shifted matrix** before removal. A `point` includes its exact value. An `open` bin excludes both endpoints, even when a neighboring eigenvalue equals one. Its width is at most \(2^{-\text{bits}}\) in input units. Each bin reports total `multiplicity` and `distinct_levels`. Several levels can share a bin.
- `vacuum_multiplicity` counts the entire kernel. `vacuum_policy` records the choice. `removed_weight` and `remaining_weight` are squared norms.
- `low_band` counts surviving dimensions in \([0,L]\) and exactly at the cutoff. `at_cutoff_weight` is the exact mass there. `visible_levels` counts distinct surviving energies with nonzero overlap in the band. Its sign answers the visibility question exactly.
- `weight` and `fraction` give **closed** lower and upper bounds on the surviving mass and its share of \(N\). Equal endpoints are exact. `fraction_precision_met` reports whether the fraction width is at most \(2^{-\text{bits}}\). If false, keep the enclosure and leave any threshold inside it unresolved. Increasing `bits` can help. For zero remaining weight the fraction and `rayleigh` are null and the precision flag is omitted.
- `rayleigh` is normalized. `shifted_resolvent` is the unnormalized \(R\). Rational results are strings.

## Why the calculation works

1. Realify a complex vector by stacking its real and imaginary parts. The matrix has block rows \((\Re K,-\Im K)\) and \((\Im K,\Re K)\). This preserves norms and the real part of the inner product. Each complex eigenvalue appears twice in the realification. Rank-one subtraction removes both real axes corresponding to \(\Omega\) and \(i\Omega\).
2. Clear denominators so \(A=dK\) in this representation and the working vector is \(u\) in integer units. For the full-kernel choice defer zero-mass removal until step 4. Newton identities with half the real traces give the monic degree-\(n\) characteristic polynomial \(P\) of the scaled complex operator. For any rational \(x\), count positive roots of \(P(x+y)\) by sign changes ignoring zero coefficients. Descartes' rule is exact here. After removing zero roots, the variations for \(y\) and \(-y\) sum to at most the degree, while all roots are real. Trailing zeros count equality. This checks positivity and cutoff membership independently of interval widths.
3. Bisect each ordered root from a strict row-sum bound rounded up to a power of two. The scaled polynomial has integer coefficients, so every rational root is an integer and is visited exactly. Count distinct levels with \(P/\gcd(P,P')\).
4. Expand \(u^T(xI-A)^{-1}u\) at infinity. Its first \(n\) moments \(u^TA^ku\), starting at \(k=0\), determine the polynomial part after multiplication by \(P\). Divide that numerator and \(P\) by their gcd to get \(T/Q\). By the spectral theorem this is a sum of simple fractions with positive residues at exactly the visible levels. The zero vector gives zero over one. At a pole \(z\), its weight in integer vector units is \(T(z)/Q'(z)\). Remove the zero residue for full-kernel subtraction. Evaluate at \(-ds\) and multiply by \(-d\) for the shifted inverse, accounting for removed mass and the squared vector scale.
5. Sum the smaller set of visible levels in the band or its complement. At irrational poles, translate both polynomials to the left bin edge with a common scale. Their degrees agree, so the scale cancels. Enclose the ratio by rational interval arithmetic only when the derivative interval excludes zero. Intersect with the physical fraction range, rounding outward to a dyadic grid. Allow up to 256 extra bisections per precision target. An unresolved atom can retain the whole unit interval. Count and support remain exact.

For dimension \(n\) and maximum bisection depth \(b\), dense powers cost \(O(n^4)\) arithmetic operations. At most a fixed nine refinement passes use \(O(n^3 b)\) operations for root counts, with \(O(n^2)\) working scalars. Integer sizes and rational reduction costs vary. The derivation assumes exact input, arbitrary-precision integer and fraction operations and a correct implementation. This is a finite calculation, without a machine-checked correspondence proof.

A finite truncation may introduce a gap or hide an entire channel. For example compressing \(\operatorname{diag}(1,3)\) onto the second coordinate leaves only energy three. To transfer a claim, justify the subspace, the omitted spectral weight, convergence of the state and energy scale, and control at window boundaries. Weak convergence alone can move mass across an endpoint carrying an atom.
