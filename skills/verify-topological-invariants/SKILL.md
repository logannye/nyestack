---
name: verify-topological-invariants
description: Check whether a topological invariant survives the permitted equivalences and whether its value can separate the given spaces, embeddings or knots.
---

# Decide what an invariant distinguishes

Name the objects, marked data and equivalence relation. For an embedding, specify whether equivalence can move the ambient space, reverse orientation or move the boundary. Distinguish homeomorphism of underlying spaces from homotopy equivalence and from an ambient isotopy.

For a concrete drawing or curve, verify [shared edges, simplicity and construction cost](../certify-geometric-realizations/references/construction-cost.md) on the actual output. An invariant alone may miss a detour on one shared edge.

1. **Define the invariant on the intended objects.** State any finiteness, compactness, regularity, orientation and coefficient assumptions. Check well-definedness under choices of chart, basepoint, triangulation or presentation. If a combinatorial model is used, exhibit its connection to the space.
2. **Prove preservation.** Transport the defining data by a general equivalence or verify invariance under generating moves and justify that they suffice. Include inverse moves. If the moves reach only a restricted class, state that restriction. Use [homological arguments](../trace-homological-arguments/SKILL.md) for induced maps and coefficient changes.
3. **Compute and compare.** Compare values in the correct target up to allowed automorphisms, sign or conjugation. Unequal values obstruct equivalence. Equal values settle the question only with a completeness theorem on this class or a separate construction. Test a pair sharing a coarse invariant and a harmless change of presentation.
4. **Check what the obstruction rules out.** A failure of ambient isotopy might leave abstract homeomorphism possible. A homeomorphism of abstract graphs might violate geometric constraints. Use [geometric realization](../certify-geometric-realizations/SKILL.md) for a coordinate requirement.

Return the category, invariant, preservation argument, values, obstruction and unresolved converse in the [mathematics workflow](../engineering-mode/references/mathematics.md). Freeze conventions before comparing two independent computations. If a worker changes the presentation, require the map back to the original object.

## Local branches of graphs

View each finite graph as a space formed by gluing intervals at their endpoints. The local valence counts the incident arms in a sufficiently small star about a point. It is intrinsic because a homeomorphism transports those local branches. Interior points of edges have valence two. Subdividing an edge adds one vertex and one edge, preserving both the Euler characteristic and the multiset of valences different from two.

From this skill directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

Two triangles sharing one vertex and three internally disjoint paths joining the same two endpoints each have Euler characteristic −1. The first has one point of valence four. The second has two points of valence three. They cannot be homeomorphic. Subdividing one edge of the first leaves its exceptional valences unchanged. These computations use finite simple graphs with no isolated vertices.
