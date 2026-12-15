---
name: certify-geometric-realizations
description: Verify a proposed point configuration, packing, embedding or tiling in its original geometry, including contacts, strict inequalities and degeneracies. Check geometric construction costs and common-edge constraints.
---

# Certify a geometric witness

State the ambient dimension, metric, allowed motions, labels, scale and boundary conventions. Identify what a single witness proves. A feasible packing gives a lower bound on the maximum count. Use [extremal bounds](../prove-extremal-bounds/SKILL.md) for the opposing inequality.

For an efficient construction, check the [construction and its cost](references/construction-cost.md) on the same output. Include curve simplicity, shared edges, coordinate precision and output size where required.

1. **Preserve the problem under normalization.** Write the map fixing position, scale or orientation and justify its inverse on all relevant cases. Keep a separate case for any zero length or vanishing determinant used as a divisor. Record whether reflections are permitted.
2. **Recover one configuration.** Supply exact coordinates or a proof that a single realization exists satisfying every constraint simultaneously. For a Euclidean Gram matrix verify positive semidefiniteness, the rank bound and reconstruction of the required distances. Pairwise compatible intervals can describe incompatible points. When only some distances are given, [test metric completions](../test-emergent-geometry/SKILL.md) before asserting embeddability.
3. **Check the original predicates.** Include distinctness, all pairs, containment, orientations and prohibited intersections. For periodic objects justify which translated copies suffice. A covering requires control of every point of the region. A motion requires control between sampled frames. Isolate contacts where strictness matters.
4. **Verify the arithmetic.** Square only after checking signs. Use exact identities for equalities and [rigorous enclosures](../certify-numerical-computation/SKILL.md) for signs. If an interval straddles zero, refine it, derive a separate identity or leave the predicate open. Perturb a known contact to both sides.

Return the witness, normalization map, full constraint inventory and the tightest inequalities or failed indices in the [mathematics workflow](../engineering-mode/references/mathematics.md). For parallel checks pin one coordinate file and compare all returned pair and boundary IDs against the original inventory. Recheck every affected predicate after moving a point.

## Four disks in a square

Place closed unit disks at (1,1), (3,1), (1,3), (3,3) inside the square with each coordinate between 0 and 4. Interiors must be disjoint. Tangency is legal. A center must have both coordinates between 1 and 3 inclusive and each squared pair distance must be at least 4.

From this skill directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

The original arrangement has four contacting pairs. Move the final center left by δ = 10⁻¹². The squared gap for pair (2,3), indexed from zero, becomes δ² − 4δ, strictly negative. Moving right instead keeps all separations legal and breaks containment. This verifies the listed arrangements only.
