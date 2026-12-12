---
name: test-model-mechanisms
description: Test whether a neural representation, feature, attention head or circuit actually mediates a behavior. Use for mechanistic interpretability, probes, ablation, activation patching and causal explanations of model internals.
---

# Test the proposed computation

Write the mechanism as a sequence of operations from input to decision. Name the internal variable, where and when it is read, the downstream computation and a plausible alternative route. Predict an input change and an internal change on which the explanations disagree. If only outputs are observable, report behavioral evidence and the internal question that remains open.

## Design a discriminating intervention

1. Establish the original behavior on matched examples. Vary the hypothesized cause separately from surface cues. Check decodability on unseen examples with a simple probe and a nuisance or shuffled-label control. A successful probe establishes access for the probe. The model may use another signal.
2. Pin the model, hook, position, normalization, cache and direction of the intervention. For a patch, record the donor, recipient and expected counterfactual output. Verify the changed tensor at the consumer. A self-patch should preserve the answer. Exercise a known effective intervention to check sensitivity.
3. Test necessity by removing or replacing the signal. Test conditional sufficiency by inserting it where the proposed downstream context is intact. Try to rescue disrupted behavior. Contrast a matched alternative site or direction, with similar size, norm and activation statistics. Measure unrelated behavior for general damage. Try an alternative perturbation closer to naturally occurring states.
4. Check competing paths. Trace what writes the signal and what reads it under ordinary inputs. Compare single and joint interventions for redundancy, compensation or interaction. A null effect at one site can coexist with a joint dependency. A rescue can open an otherwise idle path.

Freeze site selection, corruption, outcome and predictions before confirmation. Report raw paired changes alongside any recovery fraction. If the unpatched contrast is near zero, the ratio is unstable. Check alternate metrics, counterexamples and fresh task families. Use `audit-data-exposure` for prior search and `design-research-studies` for the experimental design.

Return the strongest supported statement about information, intervention effects or the original computation. Include the failed prediction, surviving alternative and next distinguishing check. Limit transfer to the tested models and conditions.

## A perfect rescue through an idle coordinate

For x equal to −1 or +1, suppose the hidden state is (x, x, 0) and the output is the second coordinate plus twice the third. The first coordinate predicts the answer perfectly. Replacing only that coordinate changes nothing.

Take the −1 state and replace its projection onto the line through (1, 0, 1) with the +1 state's projection. The difference of the two projections is (1, 0, 1). The patched state (0, −1, 1) gives +1, a perfect rescue. Inspecting the readout reveals what happened. The patch wrote into the third coordinate, which is always zero on natural inputs. The second coordinate carries the ordinary computation.

For related pitfalls see [Makelov et al. on subspace interventions](https://arxiv.org/abs/2311.17030) and [Zhang and Nanda on corruption and metric choices](https://proceedings.iclr.cc/paper_files/paper/2024/hash/06a52a54c8ee03cd86771136bc91eb1f-Abstract-Conference.html).
