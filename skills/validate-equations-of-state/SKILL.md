---
name: validate-equations-of-state
description: Check whether pressure, entropy, energy and response functions describe the same thermodynamic state. Audit equation of state tables, potential derivatives, interpolation, phase coexistence and stability.
---

# Check a thermodynamic table before using it

Fix the material, composition, conserved charges, ensemble, equilibrium timescale, phase and units. Give the independent variables, allowed domain and conversion between density and specific volume. Distinguish equilibrium derivatives from derivatives with composition frozen during the perturbation.

1. **Recover one potential.** For specific Helmholtz energy f(T,v) at fixed composition use s = −∂f/∂T, p = −∂f/∂v and u = f + Ts. Match reference offsets before comparing energies. Track which variables stay fixed through each derivative. For a smooth potential check ∂p/∂T at fixed v against ∂s/∂v at fixed T.
2. **Audit what the solver reads.** Repeat the identities on the interpolants used at runtime. Compare independently differentiated values at nodes, within cells and on each side of joins. Scale residuals using physical units and separate table uncertainty from interpolation and differentiation errors. For a smooth patch integrate −s dT − p dv around a small closed loop. A nonzero circulation beyond the error budget rules out a common potential there.
3. **Test admissibility.** Within a strictly stable single phase check positive heat capacity T(∂s/∂T)ᵥ and negative pressure slope at fixed temperature. Derive the sound speed along the physical perturbation path and check any required causality bound. For mixtures also check composition stability under the permitted variations. At coexistence check equilibrium conditions, phase fractions and latent heat separately. A pressure plateau can be physical.
4. **Challenge extrapolation.** Exercise low and high limits, boundaries of the published table and a trajectory crossing a phase interface. Record extrapolations and failed inversions. Use [numerical enclosures](../certify-numerical-computation/SKILL.md) for whole patches and [critical phenomena](../test-critical-phenomena/SKILL.md) for scaling claims.

Return potential, interpolation version, coordinates, admissible patches, derivative residuals and phase rules through the [physics workflow](../engineering-mode/references/physics.md). Give the [conservation solver](../verify-conservative-discretizations/SKILL.md) a way to reject unsupported states. Reopen if it changes interpolation or derivative conventions.

## Matching the nodes can miss the derivatives

From this directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

Use dimensionless f = (v−1)² − (T−1)(v−1) − T²/2. Add δ(T−1)(T−2) to the pressure alone. Values agree at T = 1 and 2 for every v, but at T = 1 the mixed derivative residual is −δ. Centered differences give exact first derivatives here because each polynomial has degree at most two in each variable. Real tables need independent error estimates.
