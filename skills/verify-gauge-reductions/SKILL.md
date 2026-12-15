---
name: verify-gauge-reductions
description: Verify a gauge fixing or physical quotient by checking constraints, orbit coverage, residual transformations, boundary charges and induced evolution.
---

# Which transformations are physically redundant?

Specify the fields or phase space, topology, allowed falloff, boundary data, charged probes and physical equivalence. Separate a transformation of the description from an action on observable states. Agreement of the bulk equations alone leaves this distinction open.

1. **Resolve the constraints.** Derive primary and secondary constraints by preservation in time. Compute their bracket matrix on the constraint surface and check its rank across strata. Handle second-class constraints by reduction or a justified Dirac bracket. For first-class generators show closure, allowed smearings, tangency and differentiability including surface terms. Check that evolution preserves the constraint surface.
2. **Find the genuine gauge directions.** Evaluate the presymplectic pairing with all allowed variations, including boundary contributions. Identify null directions and test integrable surface charges and fluxes. A nontrivial charge can act physically. Examine disconnected or large transformations, holonomies, edge degrees of freedom and sector labels separately. For a quantum quotient also [audit the measure and anomalies](../audit-quantum-symmetries/SKILL.md).
3. **Check the quotient both ways.** Show equivalent representatives map to the same data and distinct orbits remain distinguishable. For a gauge slice, check existence, copies, residual stabilizers and singular patches. Local invertibility of the gauge condition cannot guarantee global coverage. Use [orbit checks](../justify-symmetry-reductions/SKILL.md) for finite actions.
4. **Descend the dynamics.** Compare the reduced bracket, Hamiltonian and observables with their pullbacks. Evolve two representatives of one orbit and verify they remain equivalent. Give a lift of each allowed reduced trajectory or state the obstruction.

Hand the [physics workflow](../engineering-mode/references/physics.md) the constraint surface, quotient map, charge convention, coverage argument and failing pair. Recheck if admissible boundaries or probes change.

## A two-link boundary

Run `python3 -IB scripts/example.py` here with Python 3.10 or later. The [example](scripts/example.py) uses binary link variables a,b and end fluxes u,v constrained by u = v. Allowed observables are the line parity a ⊕ b and both end fluxes. Evolution toggles a by u. Flipping both link variables preserves each observable, connects every copy and induces evolution on four orbits.

Flipping both fluxes preserves the constraint but changes a measured charge. Using only the identity leaves duplicate representatives. Even with the correct interior shift, a step that erases b sends two representatives of the same orbit to different line parities. The script checks the eight constrained states and searches their pairs for a witness. This discrete orbit test supplies no continuum bracket or boundary theorem.
