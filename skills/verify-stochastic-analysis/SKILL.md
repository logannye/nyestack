---
name: verify-stochastic-analysis
description: Formalize changes of law, stopping arguments, conditional expectations and stochastic integrals.
---

# Validate a probabilistic step

Specify the base law, initial distribution, clock, filtration, event and target law. State whether paths are full histories or observed prefixes. Identify conditional expectations up to the correct null sets.

For a change from P to Q, check Q absolutely continuous with respect to P, a nonnegative density L, its unit P expectation and the integral identity on the required events. A prefix uses the conditional projection of L. Compute relative entropy in its declared direction. Test a P-null event receiving positive Q mass and a zero-density row carrying zero Q mass.

For stochastic integration establish predictability, integrability and the calculus convention. For stopping check the stopping-time property and the precise boundedness or uniform integrability needed for passage to the limit. A nonnegative local martingale alone need not preserve mean. Keep finite-horizon, infinite-horizon and regulator limits separate.

For a second-moment transfer, quantify the cost under P. Even an exact finite inequality cannot supply a uniform cost as the family grows. Return the checked inequality, law and horizon, support test and any open limiting step.
