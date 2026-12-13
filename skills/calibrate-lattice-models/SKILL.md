---
name: calibrate-lattice-models
description: Check a line of constant physics, scale setting or renormalization steps across lattice spacings. Use when masses, couplings, a common clock and independent observables must belong to one trajectory.
---

# Which lattice runs describe the same physics?

Give the actual trajectory or say what would establish one. A family of conditional estimates can be useful even when the required trajectory is unknown.

1. **Specify a run.** Record the action or Hamiltonian, regulator, bare couplings, volume, boundary conditions, background charges, Gauss law, vacuum and normalization. Separate dynamical links from fixed backgrounds. Test the constraint on the states and the generator before compression. Use [fermionic operators](../audit-fermion-algebra/SKILL.md) when signs or intermediate charge sectors matter.
2. **Set the scale.** Fix a reference reading with known physical value. Define independent dimensionless matching targets, tolerances, the physical clock and a diagnostic outside the fit. State which masses are pole energies, thresholds or effective masses at specified physical separations. A choice of units can absorb one speed. Test the remaining ratios. Preserve joint errors across readings.
3. **Trace one family.** Require simultaneous matching at each spacing and a justified transition between successive runs. Distinguish an isolated fit, a path through a finite table, a subsequence accumulating at zero and a full limiting trajectory. State the order of the continuum, truncation and volume limits.
4. **Transport the errors.** Identify the renormalization map, domain, relevant directions, operator mixing and field normalization. Track amplification of earlier errors, including truncation and tuning. Recheck the range of every local estimate after transport. Use [uniform bounds](../prove-uniform-bounds/SKILL.md) for the infinite tail and [spectral analysis](../analyze-quantum-spectra/SKILL.md) for the relation between a reading and its physical interpretation.
5. Report the fixed and running quantities, the first failed or unresolved condition, the results on the selected family and the evidence still needed for existence or universality.

## Try a conflicting calibration

From this directory run the [finite path checker](scripts/match.py) on the [example](examples/example.json) with Python 3.10 or newer.

```sh
python3 -IB scripts/match.py examples/example.json
```

Rows B and C meet different targets. D meets both with a frozen background. The result is `excluded` for the supplied dynamical table. Change B's speed interval to `[1,1]` in a copy and repeat. Expect `matched` with path A, B. The separate error budget is still inconclusive.

See the [method, input convention and repair examples](references/method.md) for how to test your own data.
