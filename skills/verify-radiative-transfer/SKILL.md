---
name: verify-radiative-transfer
description: Check how radiation propagates from an emitter to an observer before detection. Validate opacity, optical depth, emissivity, scattering, frequency shifts and polarization transport against reference solutions.
---

# Follow radiation to the observer

Pin the emitted and received quantities. Distinguish specific intensity, flux integrated over a solid angle, photon counts and energy. Record path orientation, boundary intensities, local frames, frequency or wavelength convention, and the polarization basis along each ray.

1. **Write the transfer law.** For scalar transport along distance s, use dI/ds = j − αI with compatible units. Track extinction and the integral of radiation scattered back into the ray separately. Check phase function normalization, frequency redistribution and any energy exchanged with matter. Confirm the geometric path length and opacity units in each cell. Preserve the transparent limit even where j/α is undefined.
2. **Compute a reference.** For constant source function S and optical depth τ, the emergent intensity is I₀ exp(−τ) + S(1 − exp(−τ)). Compare vacuum, pure absorption, matched incident intensity, optically thick and thin limits. For pure emission with zero opacity integrate j directly. At small τ check cancellation in the source factor. Compare split and unsplit homogeneous paths.
3. **Test frame and basis changes.** For collisionless propagation in vacuum compare Iν/ν³ along the same ray in frequency coordinates. Transform frequency bins and integration measures as well. For polarized transfer rotate incident Stokes components and the propagation operator consistently. Rotate back before comparing observables and check I ≥ 0 and Q² + U² + V² ≤ I².
4. **Close the budget.** Reconcile incoming, emitted, escaped, absorbed and stored energy on the same domain, with frequency shifts and frame conversions explicit. Refine spatial, angular, spectral and temporal grids independently. Use [solution checks](../verify-differential-equations/SKILL.md) for numerical errors and [simulation fidelity](../test-simulation-fidelity/SKILL.md) for agreement with the phenomenon.

In the [physics workflow](../engineering-mode/references/physics.md), send the emergent field with geometry, units, bin edges, basis, loss budget and uncertainty to the [detector model](../validate-observation-models/SKILL.md). Recompute after changing opacities or illumination.

## A polarized beam in a uniform slab

From this directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

Each layer contributes optical depth ln 2. An incident intensity of 10 remains 10 in vacuum but becomes 5 after one absorbing layer with no emission. A transparent-only check would miss a solver that always returns 10. The script also rotates the linear polarization basis, propagates and rotates back. The example assumes isotropic attenuation and an unpolarized source.
