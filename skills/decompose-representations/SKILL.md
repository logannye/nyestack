---
name: decompose-representations
description: Decompose group or algebra representations into invariant pieces. Check characters, multiplicities, restriction, semisimplicity, field dependence and whether a filtration splits.
---

# Decide whether the proposed pieces form a direct sum

Specify the acting group or algebra, coefficient field or ring, characteristic, action side, dimension and basis. Check the defining relations on the proposed action. For a group action verify invertibility. Fix whether the goal concerns composition factors, a direct sum, an isotypic component or an explicit change of basis.

1. **Justify the decomposition method.** State where semisimplicity or a splitting field is used. For an ordinary finite group representation over ℂ one can recover irreducible character multiplicities by summing χ(g) times the conjugate of the candidate character over all g and dividing by the group order. Weight class representatives by class size. Check the irreducible list and its normalization. If the characteristic divides the group order, this division fails and a separate splitting argument is needed.
2. **Build the components.** Check invariance under every generator and provide intertwining maps. For proposed projectors verify commutation with the action, idempotence, pairwise zero products and sum equal to the identity. Over a field, concatenate the component bases and check that there are exactly dim V columns and that all are independent. For free modules over a ring exhibit a two-sided inverse for the change of basis. A sum of dimensions alone can count the same subspace twice.
3. **Recover the action.** Compare the reconstructed matrices, dimension and available character values to the original. On restriction to a subgroup repeat the multiplicity and splitting checks there. After extending scalars, state separately whether the summands descend. For an extension verify a section respects the action, or return only a filtration.
4. **Record the precise conclusion.** Include field, basis, component maps, multiplicities, independent reconstruction, exceptional characteristics and unresolved splittings. When workers handle separate components, require common generator names and basis conventions. Have one integrator check mixed projector products or the combined change of basis.

Use [algebraic maps](../compare-algebraic-structures/SKILL.md) to validate the source action and [homological arguments](../trace-homological-arguments/SKILL.md) for extension classes. See the [mathematics guide](../engineering-mode/references/mathematics.md).

## The two-dimensional swap action

Let the generator of the cyclic group of order two exchange the coordinates of a plane. Its square is the identity. The vectors (1,1) and (1,−1) are fixed and negated respectively. Their determinant is −2, so they give a basis over the field with three elements.

Over the field with two elements these lines coincide. On any invariant line the generator must act by a nonzero scalar, necessarily one. Hence the diagonal is the only invariant line. The quotient by it is also one-dimensional and trivial. The two composition factors are trivial, yet a direct sum of two trivial representations would fix every vector.

Run the [example](scripts/example.py) from this directory.

```sh
python3 -IB scripts/example.py
```

The script enumerates invariant lines by their actual points. In characteristic two the swap and the identity have equal traces, while their numbers of fixed vectors are two and four. Check what survives a change of field before accepting multiplicities as a decomposition.
