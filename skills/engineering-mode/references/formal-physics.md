# Connect a physical claim to its proof

Start with a question that can distinguish two models. Suppose a detector measures a transition and the proof bounds the energy of a state. Does that bound concern the state the detector prepares, in the same sector, with a common calibration?

| Decision | Evidence to carry forward |
| --- | --- |
| [formalize-mathematical-physics](../../formalize-mathematical-physics/SKILL.md) | A dictionary of physical symbols, units, state spaces, allowed histories and a well-typed target with an inhabited example. |
| [audit-physical-assumptions](../../audit-physical-assumptions/SKILL.md) | A premise register and predictions with measurement map, independent inputs, falsifier and scope. |
| [verify-operator-theory](../../verify-operator-theory/SKILL.md) | Domains and inclusions, proof of the precise operator property and a cutoff challenge. |
| [verify-stochastic-analysis](../../verify-stochastic-analysis/SKILL.md) | Probability space, filtration and support obligations with a checked change of measure or stopping step. |
| [verify-theorem-correspondence](../../verify-theorem-correspondence/SKILL.md) | Separate source and elaborated contracts, both implication directions where required and a distinguishing control. |
| [audit-proof-dependencies](../../audit-proof-dependencies/SKILL.md) | A versioned dependency graph with local parameters, logical axioms, imported trust and invalidation paths. |
| [integrate-formal-theories](../../integrate-formal-theories/SKILL.md) | One compiled composition theorem with interface equalities, joint consistency test and all residual hypotheses. |

Use the [proof replay guide](../../formalize-mathematics/SKILL.md) for the derivation itself. If a result already has a fixed self-adjoint operator and the question concerns which energies a probe sees, use [spectral analysis](../../analyze-quantum-spectra/SKILL.md). When a constant must work at every cutoff, use [uniform bounds](../../prove-uniform-bounds/SKILL.md).

## A mismatch that can survive replay

For positive integers n take a two-dimensional Hamiltonian with diagonal entries 0 and n. Its lowest energy is always zero. A source concentrated on the second coordinate has energy n and zero ground-state weight. Each finite matrix is self-adjoint and each source has a finite energy. Neither observation establishes a uniform energy bound for that source. The first coordinate supplies a positive control with the same Hamiltonian and energy zero at every cutoff.

In the combined proof, use one source variable wherever the observer and the operator argument refer to the same preparation. Test the adapter with both coordinates. Record which result changes if the source, sector, units or cutoff family changes. Keep the physical identification of the source in the premise register.

For the mathematical steps in a model, use the [mathematics guide](mathematics.md) to check regularity, interchange of limits and integrals, probabilistic bounds and the final proof. Keep physical interpretation and mathematical assumptions explicit throughout.

For the connection to physical states, instruments and dynamics, use the [physics guide](physics.md). Keep formal equivalence, computational cost and experimental agreement as separate conclusions.
