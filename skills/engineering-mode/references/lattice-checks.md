# Six checks on one dynamical link

Run this example with Python 3.10 or newer and all six linked skills installed together. From the repository root use

```sh
python3 -IB skills/calibrate-lattice-models/scripts/one_link.py
```

The [driver](../../calibrate-lattice-models/scripts/one_link.py) uses a fixed Hilbert space. Changing energy units is a control for the calculation. It adds no spatial sites. There is no claim of convergence to a continuum theory.

## Build the physical sector before interpreting the spectrum

Take two spinless modes with exactly one particle and one two-state link. Write \(E\) for its electric operator with eigenvalues \(e=\pm1\), and \(F\) for the flip of \(e\). Define local charges \(G_j=(-1)^{n_j}E\). This is a finite \(\mathbb Z_2\) construction in the spirit of [Schweizer et al. on dynamical gauge fields](https://arxiv.org/abs/1901.07103). All conventions and numbers below are fixed for this exercise.

1. [Fermion signs](../../audit-fermion-algebra/SKILL.md). In the one-particle sector, \(T=c_0^\dagger c_1+c_1^\dagger c_0\) swaps masks 1 and 2 with positive amplitudes. Both local parities change sign. A hop accompanied by \(F\) therefore preserves both charges. Without the link flip both physical hops leave the selected sector. The driver enumerates the transitions before projecting.
2. [Observable algebras](../../identify-quantum-subsystems/SKILL.md). Fix charges \((-1,+1)\). The allowed pairs (mask, electric field) are \((1,+1),(2,-1)\). On this space the first parity equals \(-E\). These two observables commute and generate the *same* diagonal algebra with two-dimensional center. Treating their readings as two independent quantum subsystems would double-count the degree of freedom.
3. [Spectral weight](../../analyze-quantum-spectra/SKILL.md). Take \(K=5I-3E-4TF\). In the ordered physical basis the matrix is

\[
K=\begin{pmatrix}2&-4\\-4&8\end{pmatrix}.
\]

It annihilates \((2,1)\) and sends \((1,-2)\) to ten times itself. Let the normalized ground state be \(\Omega=(2,1)/\sqrt5\). For the probe \(E\Omega\), subtract the chosen vacuum. The remaining squared norm is \(1-|\langle\Omega,E\Omega\rangle|^2=1-(3/5)^2=16/25\), all at energy ten. The script inputs the integer vector \((2,-1)\) and divides the returned squared weight by five. The measurement includes the upper endpoint.

## Follow the same observable across the calculations

4. [Scale matching](../../calibrate-lattice-models/SKILL.md). For \(a=1/2,1/4,1/8\) use lattice generator \(aK\). The fit uses only the physical gap, obtained by dividing the excited energy by \(a\). Check the dimensionless weight on the chosen path. This synthetic control has an answer known in advance. It cannot validate a prediction on new data.
5. [Reflected norms](../../check-field-reconstruction/SKILL.md). Use physical time unit \(\delta=\log(2)/10\). The connected correlator is \(C(t\delta)=(16/25)2^{-t}\). For times 1, 2 and 3, the reflected form is the outer product of \((4/5)(2^{-1},2^{-2},2^{-3})\) with itself. Expect rank one. This finite positive form supplies no evidence about spacelike commutators.
6. [Uniform estimates](../../prove-uniform-bounds/SKILL.md). For every \(a>0\), multiplication by \(a\) preserves the eigenvectors and scales the window to \([0,10a]\). This proves the same \(16/25\) weight for the whole rescaled family. The calculator uses that analytic lower bound to bound the reciprocal. A list of three successful probes would leave this inference open.

For a real refinement, replace the unit conversion with an actual family of physical spaces and dynamics. Supply comparison maps, common calibration, gauge constraints and control of discarded sectors. Reopen each downstream claim that used the fixed eigenvectors or the exact time scale.
