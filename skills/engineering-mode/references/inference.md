# What can a finite observation settle?

A learner sees labeled bits. Zero always carries the label zero. The label on one is an unknown fixed bit. The learner has to return a single classifier after a fixed number of independent samples.

If the sample contains a one, use its label. Otherwise flip a fair coin once. The [upper bound](RareLabel.lean) evaluates that strategy. For a matching lower bound, look at the sample containing only zeros. It has the same probability and the same labels in both worlds. Any randomized learner must guess incorrectly at least half the time in one of them, conditional on that sample.

At a strict error tolerance of one quarter, an input probability of exactly one quarter makes the strategy's failure probability zero. Input probabilities just above one quarter expose its worst case. The [least uniform bound](SharpRisk.lean) for four draws is 81/512. For five it is 243/2048. The theorem proves that five is the first sample count meeting a failure budget of one eighth. The argument ranges over rational input probabilities and learners with a common finite coin denominator. Allowing a query at one would change the problem.

## Use a result

Start with the [proof table](proof-inference.json). In a trusted checkout, look up a guide or retrieve the source closure for several questions.

```sh
LIB=skills/engineering-mode/scripts/proof_library.py
python3 -IB "$LIB" find --guide develop-learning-theory
python3 -IB "$LIB" show rare-label first-gap local-solution --sources
```

Keep the hypotheses with the application. The [replay procedure](foundations.md#inspect-and-replay) checks the named declarations and the dependency from each application to its law. A receiving project must still prove the correspondence of its inputs, semantics and observation.

| Decision | Lookup | What to check before use |
|---|---|---|
| Identify a finite intervention total | [strata](Stratum.lean) | Check support in every stratum and supply the precise consistency and conditional mean equalities. |
| Stop at the first unsupported action | [first-gap](FirstGap.lean) | Include all target paths. Bound complete returns, including earlier rewards. |
| Change the site mixture | [mixtures](Mixture.lean) | Supply two feasible endpoints, equal total weight and the required coordinate comparisons. |
| Measure conditional coverage | [mode-coverage](Draws.lean) | Keep the prompt and target mode fixed. Sampling is independent with replacement. |
| Bound strict failure | [rare-label](SharpRisk.lean) | Keep the classifier fixed after training. Distinguish the supremum from evaluation at the boundary. |
| Compare a purchase with uniform choice | [purchase](ChoiceGain.lean) | Supply all eligible tickets and compare scores under one budget. |
| Reweight a policy | [tilted-policy](Tilt.lean) | Evaluate the proxy and the independent test on the same normalized law. |
| Redistribute tokens | [token-mean](Gradient.lean) | Preserve the weighted multiset and both signed totals. The calculation uses exact arithmetic. |
| Accept a forecast | [scale-check](ScaleHold.lean) | Supply a nonempty reserve with fixed units, predictions and tolerance. A relative win alone cannot qualify a forecast. |
| Prove the least eventual period | [orbit-period](OrbitCycle.lean) | Use full state equality, distinct states before the return and the closing edge. |
| Check a disk packing | [disk-packing](DiskPack.lean) | Clear denominators, reject negative centers and supply the plane laws. Check all walls and pairs. |
| Decide whether an extension splits | [extension-parity](Presented.lean) | Identify both relations, the subgroup and the quotient projection. The normal form has a proved universal property. |
| Count roots after base change | [square-fiber](Quadratic.lean) | Supply a root in a splitting domain. Searching only the base field can miss both geometric roots. |
| Compare exceptional valences | [local-valence](LocalArms.lean) | Establish the local charts. A homeomorphism can move a two-arm vertex into an edge. |
| Replace a vanishing normalization | [shrinking-scale](UniformRate.lean) | One comparison factor must hold at every index. A weak upper bound alone cannot prove divergence. |
| Change the shape of a partial sum | [rectangle](OuterCorner.lean) | Track the last uncovered column and retain its denominator. |
| Prove a local solution | [local-solution](Contraction.lean) | Establish completeness, invariance, contraction and equivalence with the original equation throughout the ball. |
| Infer convergence in a stronger norm | [tent-energy](TentEnergy.lean) | Check slope energy separately from height and squared mass. The formulas concern exact affine elements. |

## Limits of the examples

The receiving checks in the repository (`tests/check_inference.py`) compare fixed program cases with Lean terms. They include a lost comparison group, a one-tick displacement of a tangent disk and a singular omitted mode. They test the correspondence at those inputs. The general statements live in the linked modules.

The [two-coordinate correction](RefinementBall.lean) supplies a complete ball and consumes the existence theorem. Extending that argument to a sequence space requires a separate proof of the tail estimate. The same distinction applies to interpreting the tent formulas as weak derivatives in a continuum library and to constructing graph charts from an edge list. Measurements, training outcomes and model fit remain outside the claims.
