---
name: verify-relativistic-evolution
description: Assess a numerical spacetime evolution. Use for Einstein constraints, slicing and shift, incoming boundary characteristics, causal contamination, waveform extraction and agreement across resolutions.
---

# Check the spacetime behind a numerical signal

Specify the equations, initial data, matter, units, sign conventions and observable. Select a common physical comparison window before inspecting the result. A stable evolution of the chosen coordinates alone says little about a physical waveform.

1. **Reconstruct the data.** Fix the formulation and constraints. For example in 3+1 general relativity with G = c = 1 and zero cosmological constant, the Hamiltonian residual is ³R + K² − KᵢⱼKⁱʲ − 16πρ. Check it, all momentum constraints, matter and gauge constraints with an independent operator. Record norms, physical locations and behavior across grid refinement, including interfaces.
2. **Follow constraint propagation.** Check hyperbolicity for the chosen gauge, admissible initial and boundary conditions, damping terms and conditioning of the evolved variables. Monitor constraints alongside independent evolution residuals and balance laws. Track interpolation, mesh refinement and any excised region. Verify [discrete conservation](../verify-conservative-discretizations/SKILL.md) for coupled matter.
3. **Bound boundary influence.** Trace incoming characteristics of the formulation, including gauge and constraint modes. Verify excision really has only outgoing characteristics relative to the computational domain. Bound the earliest possible contamination of the extraction region, including numerical stencil effects. Move the outer boundary at fixed interior resolution. Refine at fixed physical boundary independently.
4. **Compare the observable.** Fix the detector frame, tetrad, retarded time, phase and amplitude convention. Match extraction surfaces by physical geometry. Vary gauge, extraction radius and resolution separately, with alignment rules declared in advance. Quantify [solution error](../verify-differential-equations/SKILL.md), finite-radius error and uncertainty in extrapolation. Report unresolved artifacts and the largest justified window.

In the [physics workflow](../engineering-mode/references/physics.md) pass the formulation, constraint histories, boundary speeds, causal window, detector prescription and refinement evidence together. Reopen comparisons across different clocks or frames. A [spacetime extension](../verify-spacetime-extensions/SKILL.md) requires a separate global argument.

## Follow a reflected pulse

From this directory run the [example](scripts/example.py) with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

Two transport modes move at speeds ±1 on a fixed line. A right-moving pulse from x = 1 passes x = 3 at time 2. Reflection at R = 8 returns it at time 12. Moving R to 10 moves the return to 16. With no incoming mode the second arrival vanishes. The discrete shift is exact on this grid. The time 12 bound assumes no other incoming disturbance. An arbitrary boundary error at time zero could reach the first detector at time 5. This example isolates a causal check and does not solve the Einstein equations.
