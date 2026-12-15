---
name: transfer-proof-methods
description: Adapt a proof technique to a new mathematical setting. Locate the first unsupported inference and distinguish an obstruction to one method from a counterexample to the target.
---

# Transfer a proof across settings

Choose a donor theorem and an independently stated recipient. If the question is whether the donor already implies the result, start with [prior art](../map-prior-art/SKILL.md). For method transfer reconstruct the proof, including tacit structure, choices, induction measures and exceptional branches.

1. Match the objects, maps, invariants and resource bounds line by line. Does the translation preserve the operation used, or merely its name? Check the direction of each implication and whether witnesses transport back.
2. Reprove the first nontrivial step under the recipient hypotheses. Try to break it on a small legal example. Isolate a precise missing property such as compactness, additivity or an effective bound.
3. Try to repair the step by changing a representation, adding a justified hypothesis or deriving a weaker conclusion. Account for losses at each repetition. Record any changed target with a new identity.
4. Give a second reader only the dictionary and the proposed bridge. Have them reconstruct the argument or supply a separating witness. Claim a barrier to a whole method class only after quantifying over that class.

## Why the basis check breaks

For a linear update on two coordinates, preservation of their sum on both basis vectors implies preservation everywhere by linearity. Run `python3 -IB scripts/example.py` here. The [affine update](scripts/example.py) sends (x,y) to (x+y,1−x−y). Both basis checks pass, but (0,0) and (1,1) fail. Matching the sum at the origin as well fixes the constant term of the affine sum and restores the argument.

Return the transferred fragment, first unsupported implication, counterexample and weakest known repair. Route a newly conjectured bridge to [auxiliary lemmas](../synthesize-auxiliary-lemmas/SKILL.md).

See the [mathematics guide](../engineering-mode/references/mathematics.md) for related decisions and the shared handoff.
