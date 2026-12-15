---
name: validate-ensemble-sampling
description: Check whether a statistical physics simulation samples the intended ensemble for a chosen observable. Examine invariant measure, sector trapping, thermalization, autocorrelation, reweighting overlap and sign cancellation.
---

# Check the ensemble seen by an observable

Fix volume, temperature, conserved quantities, composition, boundary conditions and the target measure π, including degeneracies and Jacobians. Specify whether the target is a sector mean, an equilibrium mixture or a time average. Select slow observables as well as the quantity of interest.

1. **Check invariance and access separately.** Derive the actual transition law including rejected steps, constraints and replica exchanges. Show stationarity directly or via detailed balance. Check communicating classes and periodicity. In a finite example enumerate reachable sectors. In a larger system try locally frozen configurations and initial states on both sides of a barrier.
2. **Measure equilibration.** Compare dispersed starts, sector residence times and returns after warmup. Estimate autocorrelation for energy, order parameters and sector indicators. For stationary draws with positive variance and summable autocorrelations use a justified lag window for 1 + 2Σρₖ and vary block length. A constant trace can signal trapping. Record observed transitions and run lengths even if all diagnostics look favorable. Use [chain diagnostics](../validate-probabilistic-inference/SKILL.md) and distinguish this evidence from a proved mixing bound.
3. **Audit weights.** For importance sampling require coverage of every contributing region. Examine largest normalized weights and overlap between adjacent ensembles. For signed contributions with magnitude weights w and signs s, the ratio ΣwsO / Σws needs a nonzero denominator. Estimate numerator and denominator errors jointly over independent runs or correlated blocks. If cancellation obscures the denominator, leave the ratio unresolved.
4. **Check against a reference.** Enumerate a small system or use an exact symmetry with matching boundary conditions. Compare multiple sizes and separately assess [finite-size behavior](../test-critical-phenomena/SKILL.md). Equilibrium weights alone cannot set [physical transition rates](../validate-rare-event-rates/SKILL.md).

Return sector coverage, conditional means, independently justified mixture weights, uncertainty by observable and unresolved sectors through the [physics workflow](../engineering-mode/references/physics.md). A worker changing boundary conditions or sampling sectors must supply a new coverage check.

## Energy can conceal a frozen spin

From this directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

Two equally weighted states have energy 3 and magnetization +1 and −1. A chain stuck at +1 reproduces the energy but misses the equilibrium magnetization 0. Exact weighting recovers the mixture when both states are available. With one state missing, retain the conditional result and flag incomplete coverage.
