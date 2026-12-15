---
name: prove-communication-bounds
description: Bound communication between parties with distributed inputs. Audit transcript rectangles, protocol trees, discrepancy arguments or a lifting theorem from query complexity. Keep ordinary single-input decision trees in the complexity guide.
---

# Prove what distributed inputs force parties to send

Fix who sees each input, who must learn the output, the promise, message alphabet, order of speakers, public and private randomness, error and cost. Distinguish worst-case bit count from expected length and number of rounds. Write the success quantifiers before fixing any coins.

1. **Reconstruct the tree.** For a deterministic binary protocol on a product domain, the root admits every pair. At a fixed prefix, the speaker's message cuts only that party's remaining input set. Each reachable transcript therefore gives a Cartesian rectangle. For a promise, intersect these rectangles with the allowed pairs. A terminal rectangle has constant output when the transcript determines the answer. If only one party must output, its private input can still matter.
2. **Choose the obstruction.** A depth-c binary tree has at most 2ᶜ leaves. Show how many disjoint leaves are required, or identify a set of cells no valid leaf can combine. An overlapping cover alone does not construct a deterministic protocol. Even a partition needs legal successive cuts to supply the claimed upper bound.
3. **Account for error.** For a sign-valued target and distribution μ, bound the absolute signed μ-mass of every rectangle by δ. Each deterministic tree with labeled leaves has correlation at most 2ᶜδ. Average over fixed random tapes under the same worst-case cost cap. Error at most ε on every input gives correlation at least 1−2ε under μ. Preserve the distribution and output convention throughout.
4. **Check any lifting step.** State the exact query theorem, gadget, block size, input split, promise, randomness and allowed loss. Verify that the composed function is the target or reduces to it at the required cost. A hard query problem can cost zero communication if one party knows everything and alone needs the answer.

## Equality with the answer at the leaf

Run `python3 -IB scripts/example.py` here. In the [two-bit equality table](scripts/example.py), the four diagonal cells have value one. Combining two would force a zero cross-cell into the rectangle. Four separate one-leaves and at least one zero-leaf force depth at least three. Sending the two row bits followed by the column holder's equality bit achieves three. If only the column holder needs the answer, the final bit can be omitted.

The example reports a missing cross-cell, checks every singleton and examines the explicit protocol's terminal sets. For background see [Roughgarden on equality](https://arxiv.org/pdf/1509.06257#page=67). Return the model, legal transcript argument, lower and upper bounds and any unresolved lifting loss. Use [statement review](../verify-theorem-correspondence/SKILL.md) and the [computer science guide](../engineering-mode/references/computer-science.md) when changing models.
