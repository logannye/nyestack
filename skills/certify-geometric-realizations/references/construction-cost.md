# Charge for the construction that realizes the geometry

Pin one procedure, output representation and input family. Establish that each output is valid **and** that producing that output fits the resource bound. Two procedures with different guarantees leave this conjunction open.

- **Curves.** Specify whether a curve must be simple, closed or only weakly simple. Test the seam, repeated points, contacts, backtracking and overlaps, including nonadjacent pieces. For a polyhedral quasigeodesic also verify that each unfolded portion is locally straight and each side angle at a visited vertex is at most π. Traversal order and all face transitions must describe the same curve.
- **Shared edges.** Identify the common labeled graph. Match coordinates and the entire trace of each shared edge up to the permitted reversal or reparameterization. Agreement at its endpoints alone can miss a detour. Verify each drawing and the exact rules for crossings between different drawings. Use [topological invariants](../../verify-topological-invariants/SKILL.md) only for the equivalence they preserve.
- **Representation.** State the input encoding, coordinate domain, exact predicates, algebraic degree and coefficient sizes when relevant. Bound the number of pieces and total output bits. A compact description needs its own correctness and decoding argument if the caller needs an explicit curve.
- **Cost.** Charge discovery, control of precision, degeneracy handling and output. A bound polynomial in a geometric ratio can be exponential in its binary description. Give one [complexity bound](../../prove-complexity-bounds/SKILL.md) covering the same construction and carry any conversion assumptions into the [computer science guide](../../engineering-mode/references/computer-science.md).

## Two polygon boundaries sharing AB

Run `python3 -IB scripts/construction_cost.py` from the skill directory. The [example](../scripts/construction_cost.py) gives A=(0,0), B=(2,0), C=(0,2), D=(2,2), E=(1,−2) and F=(1,−1). Coordinates are exact integers. A cycle includes the edge back to its first vertex. The second cycle is fixed for each trial. The first starts at ABCD and can swap adjacent entries in its linear list. The budget is one swap.

| First construction | Second cycle | Result |
|---|---|---|
| Keep ABCD | BAE | BC crosses DA. |
| Swap the first pair twice, then the last pair | BAE | ABDC is simple and shares AB, but costs three swaps. |
| Swap the last pair | BFAE | Both cycles are simple, but BFA detours from AB. |
| Swap the last pair | BAE | One swap produces simple cycles sharing exactly the required edge. |

The two boundaries occupy opposite closed half-planes. In the accepted case they meet along AB. The program computes intersections with integer determinants and bounding boxes, and compares shared labels in one coordinate table. Its cost measures construction swaps only. It supplies no running-time bound for arbitrary geometric inputs.
