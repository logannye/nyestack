---
name: derive-graph-decompositions
description: Construct a graph decomposition or recognize a structural graph class. Check width conventions, class coverage, reconstruction, rejection witnesses and the cost of finding a decomposition.
---

# Recover the structure from the graph

Write the exact input promise. A solver given a width-k expression may use its parse tree immediately. On a raw graph the missing step is to find a valid expression or justify rejection. Pin the width measure, labels, allowed operations and whether k is fixed, supplied or existential.

1. **Verify the representation.** Reconstruct the original graph with its required marks. For tree decompositions, check the tree, vertex and edge coverage, connected occurrence of each vertex and maximum bag size minus one. For clique-width expressions, replay creation, disjoint union, joins and relabeling. A bound for one representation needs an explicit conversion to yield another.
2. **Find or exclude it.** Prove that each chosen split preserves every required solution or that all necessary alternatives are explored. Justify progress, terminal cases and the rejection certificate for the whole class. Failure of one proposed decomposition usually leaves others open. An approximation yielding width f(k) may support a solver while leaving exact recognition at k open.
3. **Join across the boundary.** State what the separator records. Prove two pieces with the same record allow the same relevant completions. Check compatibility, reconstruct a witness and verify it on the original graph. For a failed extension try [minimal counterexamples](../analyze-minimal-counterexamples/SKILL.md). Send canonical representatives, orbit coverage and inverse relabeling to [symmetry reductions](../justify-symmetry-reductions/SKILL.md).
4. **Count the entire algorithm.** Include discovery or exclusion, expression size, state count, table joins and reconstruction. Distinguish n raised to an exponent depending on k from a bound f(k) nᶜ with one c. Return the input contract, construction or obstruction, lifting argument and cost in the [computer science guide](../engineering-mode/references/computer-science.md).

## An invalid order on a valid forest

Run the [example](scripts/example.py) here with `python3 -IB scripts/example.py`. It uses simple undirected graphs and a width-at-most-one elimination order. Every vertex may have at most one later neighbor. No fill edges are needed in this case.

Given an order, color vertices in reverse, choosing the opposite of the sole colored neighbor when present. Every edge is checked at its earlier endpoint. On the path 0–1–2–3, the order 1,0,2,3 fails at vertex 1. The order 0,1,2,3 succeeds.

For recognition, repeatedly remove any vertex of degree at most one. A nonempty finite forest always has such a vertex, by taking an endpoint of a longest path. Deleting it preserves acyclicity. Conversely, the first vertex removed on a cycle would have two surviving neighbors. If removal stalls, the residual vertex set certifies minimum internal degree at least two. Its first vertex in any order violates the width bound. The four-cycle therefore fails recognition despite admitting a two-coloring.

The example checks a supplied order in polynomial time and finds an order or obstruction with at most n rounds of full scans, O(n³) time under unit-cost set membership. This argument covers width one. Larger widths require new proofs about fill edges and choices.
