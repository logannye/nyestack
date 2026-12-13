---
name: analyze-quantum-spectra
description: Determine which energies and symmetry sectors an observable can see. Use for Hamiltonian gaps, spectral measures, vacuum subtraction, operator inequalities and resolvent or heat kernel bounds.
---

# Which low energies does the observable see?

A low eigenvalue can have zero weight in a correlation function. Write the target first. Is it the bottom of the spectrum in a sector, the support of a particular spectral measure, or a quantitative lower bound on its mass in a window?

## Keep the state in the argument

1. Fix the Hilbert space, inner product, constraints, boundary conditions and energy units. Give the self-adjoint realization of the Hamiltonian and a lower reference energy. Check whether it is attained. Record the form domain for energy estimates and the operator domains for products.
2. Construct the vector, for example by applying a smeared observable to a chosen ground state. Track its norm. Specify whether subtraction removes one vacuum direction or the whole ground space. Test a degenerate ground space where these differ. Mark a normalized quantity undefined if the surviving vector vanishes.
3. Justify the sector restriction by a reducing projection and check where the observable sends the state. Allow for selection rules, null vectors and cancellations. State the interval endpoints and distinguish a threshold in continuous spectrum from an atom. Sum weights over a degenerate eigenspace before comparing bases.
4. Choose a bound in the required direction. A trial energy gives an upper bound on a spectral infimum. A gap lower bound needs control of every admissible vector. To prove visibility, bound the projection of the **prepared** vector. Check directions and domains before converting form order into a resolvent, heat or spectral projection comparison. The [worked arguments](references/finite-spectra.md) include a failed heat comparison.
5. Report the sector, vector, subtraction, energy window, multiplicities, weights and evidence separately. For a compression, check invariance or bound the coupling to discarded states. Give the unresolved transfer step. For a regulator limit, use [prove-uniform-bounds](../prove-uniform-bounds/SKILL.md) to track the normalization, energy scale and constants across the same family.

## Try a dark mode and a visible mode

From this directory run the [finite matrix tool](scripts/spectrum.py) with Python 3.10 or later.

```sh
python3 -IB scripts/spectrum.py examples/example.json
python3 -IB scripts/spectrum.py examples/visible.json
```

Both matrices have one surviving level in the closed band from zero to one. The first vector has zero weight there. Adding its missing component gives weight one and normalized fraction one half. Check `low_band.visible_levels` for support even when weight bounds are wide.

The [input and results guide](references/finite-spectra.md) explains exact rational and complex inputs, precision limits and recovery. The tool covers only the supplied matrix and vector. For arithmetic on approximate source data use [verify-numerics](../verify-numerics/SKILL.md). For a general theorem use [develop-mathematical-theory](../develop-mathematical-theory/SKILL.md).
