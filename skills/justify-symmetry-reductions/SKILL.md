---
name: justify-symmetry-reductions
description: Decide when a proof or search can work up to symmetry. Certify group actions, canonical representatives, orbit coverage and stabilizer weights for labeled counts.
---

# Prove that a symmetry reduction preserves the question

Write the original domain and what the consumer wants to recover. One representative can suffice for existence. Counting labeled solutions requires their multiplicities. A witness for a fixed labeling may need an explicit inverse relabeling.

## Check the action before dropping cases

1. Specify the group, action and data that must stay fixed. Prove identity, composition and preservation of the domain, constraints and objective. For an output that changes under relabeling, specify its transformation law. Trace an example back through the inverse. A board symmetry can move a given clue or reverse a directed edge.
2. Prove that each input maps to a representative in its own orbit. Preserve the transforming element. To claim one representative per orbit, also prove the canonical form is constant across each orbit. For partial assignments, show some complete representative survives every pruning step along a construction path. A canonicalization of completed objects alone leaves this obligation open.
3. For a finite group, each fiber of the map from group elements to images of x is a coset of the stabilizer of x. Weight each complete orbit by the group order divided by that stabilizer's order. For a nonuniform measure, sum actual probability mass. Infinite groups require a separate argument.
4. Check the smallest asymmetric case and an object with extra symmetries. Deliberately mark a vertex and retest invariance. On failure restrict the action to the subgroup fixing the data, or carry the marks explicitly.

Keep the action, representative, inverse witness, stabilizer and scope together. When dividing work, partition canonical keys and retain the original object IDs. Have [verify-exhaustive-search](../verify-exhaustive-search/SKILL.md) reconcile disjoint coverage and retries. Reopen affected cases on a change of marking, equivalence or counting convention. Follow the [mathematics guide](../engineering-mode/references/mathematics.md) for proof handoff.

## Four positions on a ring

From this skill directory run [the example](scripts/example.py) with `python3 -IB scripts/example.py`. Rotation partitions 16 binary words into six orbits. Multiplying six by four would count 24. The constant words each contribute one, the alternating orbit contributes two and the remaining three orbits contribute four each.

The number of ones survives rotation. Requiring the first position to be one splits the orbit of 0001. The representative fails that requirement while 1000 passes. Reconstruct each original word by rotating its representative by the reported shift.
