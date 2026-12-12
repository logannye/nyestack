---
name: design-representations
description: Choose an encoding, inductive bias, pooling rule or latent representation. Test which distinctions a model must preserve and how its features should change under transformations.
---

# Find the distinction the model cannot afford to lose

Specify the inputs, target and information available at prediction time. Write a pair of examples whose outputs must differ. Ask whether a downstream decoder could distinguish them after embedding, pooling, masking and quantization. A collision across incompatible labels rules out exact recovery from those features, however expressive the decoder.

## Design around the required transformations

1. List transformations of the object and changes of coordinates separately. Write the required action on the target. An invariant stays fixed. An equivariant output transforms in a specified way. Include permutations, symmetries that fix the input and boundaries where the action ceases to apply. State whether the relation is exact, approximate or a distributional assumption.
2. Specify the encoder, intermediate shapes and readout. Trace where information can mix, how far a signal can travel and where ordering, scale, phase or orientation disappears. Check what the readout can reconstruct from the retained features. Include auxiliary inputs and skip connections when claiming impossibility.
3. Construct two rival encodings and a simple fixed feature baseline. Identify the cheapest missing statistic that separates a collision. Check the repair on the motivating pair, a label-preserving transformation, a composition and a degenerate case. Count storage, precision and computation. If decoding needs the original input, include its retrieval.
4. For learned features, compare encoders and augmentation separately at matched capacity, information, optimization budget and readout. Test transfer to new transformations. A probe that decodes a property establishes accessibility under that probe. Use `test-model-mechanisms` for causal use by the model, `apply-information-theory` for a quantitative information limit and `stress-test-generalization` for transfer.

Return the transformation law, decisive collision or reconstruction, proposed change, costs and remaining ambiguities. Limit a successful finite search to the domain actually enumerated.

## Can the robot distinguish a left turn from a right turn?

An ordered triple of waypoints defines a signed turn. All pairwise distances are unchanged by reflection. Reversing orientation can nevertheless reverse the target. Translation and proper rotation preserve it. These constraints differ even though each transformation preserves distance. Compare the [symmetry choices in EGNN](https://proceedings.mlr.press/v139/satorras21a.html) when choosing how to handle reflections.

Run [the example](scripts/example.py) from this directory with `python3 -IB scripts/example.py`. It enumerates ordered triples of distinct points on a 3 by 3 grid. A table indexed by squared edge lengths must make errors on this uniform population. Adding the sign of the two-dimensional determinant resolves every class, including collinear triples. The proof follows from the determinant multiplying by +1 under a proper rotation and −1 under reflection. For nearly collinear floating-point observations, use `verify-numerics` before trusting the sign.
