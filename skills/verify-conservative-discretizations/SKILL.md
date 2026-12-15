---
name: verify-conservative-discretizations
description: Check whether a numerical update respects a physical balance law. Use for finite volume face fluxes, interface exchanges, source terms, mesh transfer, discrete entropy and conservation defects.
---

# Reconstruct a discrete balance from the update

Name the physical quantity, control volume, time slab and sign convention. Distinguish a local balance, a global invariant and a one-sided inequality. A global total can hide incorrect transport between cells.

1. **Identify the integrals.** Express stored densities as cell contents with the correct volumes, weights and metric factors at each time. Integrate source and boundary terms over the same slab. Derive the balance from the continuum law. For a moving grid include transport by the faces themselves and check that a uniform field remains uniform when the law requires it.
2. **Trace the actual flux.** Capture the flux used by each side after reconstruction, limiting, subcycling and stage weights. In one dimension orient all fluxes to the right. Check ΔUᵢ + Fᵢ,right − Fᵢ,left − Sᵢ = 0 in every cell and Fᵢ,right = Fᵢ₊₁,left at every interior interface. Check outer faces against prescribed data. Compare coarse fluxes with the sum over fine faces and time steps. Audit remapping and any correction after the nominal update.
3. **Check admissibility.** For the chosen weak solution specify the entropy pair, inequality direction, boundary entropy and physical dissipation. Test positivity, equilibrium preservation and any divergence constraints separately. A conservative update can still admit a spurious shock. Derive a rounding allowance from the implemented [arithmetic](../verify-numerics/SKILL.md) before comparing residuals.
4. **Stress the rule.** Use a uniform state, a manufactured source, a discontinuity crossing a refinement boundary and opposite local errors that sum to zero. Record the first offending stage, face, cell and signed defect. A test of captured steps does not prove the update rule for all data.

Pass the flux convention, mesh history, physical sources, residuals and unresolved stability or entropy conditions through the [physics workflow](../engineering-mode/references/physics.md). Send transport assumptions to [kinetic closure](../validate-kinetic-closures/SKILL.md) and solution error to [differential equation verification](../verify-differential-equations/SKILL.md). A continuum claim still requires [convergence](../establish-continuum-limits/SKILL.md).

## When totals agree

From this directory run the [example](scripts/example.py) with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

The first two cells start with contents (3,1). Unit inflow and outflow with interior flux 2 yield (2,2). Leaving (3,1) unchanged keeps the total correct but gives local defects (1,−1). A separate three-cell case even passes each local equation while neighboring face reports disagree. A boundary injection of 2 with zero outflow legitimately increases the total. The script checks exact integrated amounts on a fixed one-dimensional mesh.
