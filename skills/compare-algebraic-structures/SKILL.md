---
name: compare-algebraic-structures
description: Decide whether groups, rings, modules or other algebraic structures admit a proposed map, embedding, quotient or isomorphism. Check generators, relations, kernels and inverse witnesses. Test physical dualities on specified sectors.
---

# Establish the exact algebraic comparison

For a proposed [physical duality](references/physical-duality.md), test the state pairing, products, dynamics and boundaries in each direction.

Declare both structures, operations, units, scalar action, base ring and the kind of morphism required. Record whether an isomorphism must preserve a filtration, grading, topology, marked subgroup or other data. Comparing the underlying sets alone forgets these conditions.

## Construct and challenge the map

1. Write the image of each generator. Verify every defining relation in the target, including commutation and torsion constraints. Explain why the chosen presentation is complete. A map from a presented cover can fail to descend to the intended object. For a quotient prove independence from representatives.
2. Check operation preservation, scalar compatibility and extra structure. Track the kernel or equivalence relation and the actual image. Produce a collision to refute injectivity or an unattainable target to refute surjectivity. Failure of one map need not rule out others.
3. For an isomorphism give an inverse and check both composites, or prove bijectivity with a reason the inverse is an allowed morphism. Surjectivity can suffice for equal **finite** cardinalities in an algebraic category with the usual homomorphisms. Test what changes in infinite or topological settings.
4. For an impossibility proof, exhibit a mismatch of a proved invariant. To claim classification by an invariant, establish that equal values imply an allowed isomorphism. If a scalar extension or reduction changes the objects, justify the inference back over the original base.

Return the presentations, images, relation checks, kernel and image, any inverse or separating witness and the exact direction obtained. When splitting by relations, keep one shared generator assignment and have an integrator compare the returned maps before composition. Use [symbolic computation](../perform-symbolic-computation/SKILL.md) for relation certificates or [representation decomposition](../decompose-representations/SKILL.md) for module actions. See the [mathematics guide](../engineering-mode/references/mathematics.md).

## The image of one generator

For an additive homomorphism from ℤ/mℤ to ℤ/nℤ sending 1 to u, the proposed formula is x ↦ ux modulo n. Its values on representatives x and x + m agree precisely when n divides mu. The formula then preserves addition by distributivity.

Run the [example](scripts/example.py) here.

```sh
python3 -IB scripts/example.py
```

- From order 4 to order 6, u = 1 sends representatives 0 and 4 to different elements. Reject this assignment before checking any kernel.
- For the same orders, u = 3 respects the relation. The kernel is {0,2} and the image is {0,3}. Passing to the quotient by the kernel gives a bijection onto that image.
- From order 6 to itself, u = 5 gives an isomorphism. Multiplication by five twice gives the identity because 25 ≡ 1 modulo 6.
