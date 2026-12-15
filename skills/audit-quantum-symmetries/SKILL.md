---
name: audit-quantum-symmetries
description: Audit quantum Ward identities, regulator dependence, chiral anomaly cancellation, symmetry breaking and the validity of a proposed selection rule.
---

# Does the symmetry survive quantization?

State the group and its global form, the spacetime dimension, background bundles, boundary conditions and the transformed observables. Distinguish a gauge redundancy, a global symmetry and a spurion transformation of the couplings. List the matter fields, chirality convention, multiplicities, representations and charge basis. Use [representation decomposition](../decompose-representations/SKILL.md) to compute the classical action on each sector.

1. **Derive the identity.** Vary the action, inserted operators, measure and boundary terms with a local transformation parameter. Fix the signs and normalization of the current. Retain contact terms. Identify the regulator, which symmetries it preserves and the allowed local counterterms. Check the proposed Ward identity in the regulated theory and after removal of the regulator.
2. **Test the obstruction.** Evaluate every relevant pure and mixed anomaly coefficient, including spectator multiplicities. Check whether counterterms only move a violation between currents, or whether specified extra degrees of freedom or inflow cancel it. Gauge consistency and a global anomaly matching requirement have different consequences. Check large transformations and bundle sectors independently of local coefficients.
3. **Recover a selection rule.** Transform initial and final states, vacuum or density operator, sources and measurement operators together. Determine whether an exact symmetry is explicitly or spontaneously broken in this setup. Identify which matrix element must vanish and exhibit a nearby allowed transition. A regulator artifact needs a controlled limit before drawing a physical conclusion.

Return a coefficient table, identity with residual terms, sector, remaining global checks and the precise surviving rule in the [physics workflow](../engineering-mode/references/physics.md). Send any obstruction to [gauge reduction](../verify-gauge-reductions/SKILL.md) before quotienting. Recompute after changing matter, chirality, boundaries or regulator.

## A missing cubic term

Run `python3 -IB scripts/example.py` here with Python 3.10 or later. The [example](scripts/example.py) checks four-dimensional Weyl fermions with integer charges under up to three U(1) factors. With left-handed weight +1 and right-handed weight −1, sum weighted qᵢ for the mixed gravitational test and weighted qᵢqⱼqₖ for every symmetric cubic coefficient. Common normalization factors drop out of the zero tests.

Left-handed charges 1, 1, −2 sum to zero but their cubes sum to −6. The pair 1, −1 cancels both. For charges (1,2), (−1,2), (0,−2), (0,−2), both pure cubes vanish while the first charge squared times the second sums to 4. These local tests alone leave global anomalies and the full regulated identity open.
