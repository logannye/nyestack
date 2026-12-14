---
name: validate-scientific-ml
description: Validate learned solvers, surrogate models, physical laws and inverse problems. Check units, discretization, conservation, stability, identifiability and agreement with independent observations.
---

# Separate the phenomenon from its numerical representation

Write the intended scientific claim, domain, units, coordinates and observable that would change a decision. Specify initial and boundary conditions, forcing, measurement process and uncertainty. Identify what the predictor can observe at use time. Separate agreement with a training simulator, agreement with an equation and agreement with the physical world.

For a claim about the solution of an equation, use `verify-differential-equations` to turn residual and boundary defects into a solution bound. For a rigorous numerical range use `certify-numerical-computation`.

## Construct a test the model could fail

1. Write a dimensional balance and list the required symmetries, sign constraints, fluxes and invariants. Derive a simple analytic limit, manufactured solution or independently computed reference. Include a perturbation that violates the claimed property and a neighbor that satisfies it. A constant solution can pass while dynamics fail.
2. Budget error from observations, reference solver, discretization, surrogate, arithmetic and sampling. Compare at the same physical coordinates and times. Vary mesh and step separately, then together. Project onto common observables with an independently checked map. Inspect boundaries, high frequencies and long rollouts. Distinguish an unstable reference from a failed learner.
3. Compare with a classical solver, simple data-only fit and hybrid when relevant. Match information and account for data generation, fitting, inference and corrections. Vary the simulator, instrument or acquisition process independently of the underlying parameters. Hold out whole regimes. Use `test-simulation-fidelity` for the reference environment and `stress-test-generalization` for transfer.
4. For inverse problems, produce two plausible parameter fields with indistinguishable measurements. Profile the likelihood or perturb along weakly observed directions. Vary the prior, sensor placement and noise. Report which quantities remain identifiable and the measurement that would separate alternatives. For a learned law, check equivalent forms and units and predict a new intervention.

Report the strongest supported claim, counterexample, validity range, worst observed violation and missing physical evidence. Use `verify-numerics` if rounding could change the decision. Residuals at training points alone cannot establish uniqueness or convergence.

## Check a numerical certificate before reporting it

Reconstruct each intermediate in its physical units from the raw inputs. Retain exact fractions or outward enclosures through extrapolation, integration and deployment normalization. Compare the reported numbers with the computation. If a tool fails, retry with an available calculator or cross-check independently by substitution. A plausible verdict cannot repair a wrong uncertainty set.

For two aligned grids with a known total and interval uncertainty, use the [exact mass balance checker](references/balance.md) when its assumptions match. Report the cell bounds, deployed masses and a feasible worst-case state. Recompute the discrepancy there and justify why no larger one is possible. Check whether an endpoint or unit conversion changes the decision.

## A mass-conserving surrogate that fails on a finer mesh

Run [the example](scripts/example.py) from this directory with `python3 -IB scripts/example.py`. Consider one step of diffusion on a periodic ring. The candidate stencil adds r times the second difference, where r is diffusivity times elapsed time divided by squared cell width. At r = 1/4 its weights are nonnegative. Halving the cell width with elapsed time fixed raises r to 1. On the fine grid compare this single step with four substeps at r = 1/4.

Both updates preserve constants and total mass. For an alternating deviation from the mean, the second difference equals −4 times that deviation. One large step multiplies it by −3. The four substeps remove it. Starting with alternating 2 and 0 produces negative densities in the large step. This manufactured mode tests the update at each resolution. It changes wavelength with the mesh and establishes no convergence rate for a fixed physical field.
