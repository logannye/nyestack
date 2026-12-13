---
name: check-field-reconstruction
description: Check what Euclidean correlators establish about a Lorentzian field theory. Use for reflection positivity, Osterwalder-Schrader reconstruction, localization, a common causal cone and Lorentz universality.
---

# Can these correlations come from a positive Hilbert space?

A correlator can be positive at every measured separation and still assign a negative squared norm to a superposition. Start with the combination of observables whose norm the proposed reconstruction must preserve.

1. Fix the state, physical observables, adjoint, reflection plane, units and regulator. Specify test functions and their supports. Show how the measured data give the reflected inner product. Recheck signs for fields with spin and identify the physical algebra in a gauge theory.
2. Test reflection positivity on linear combinations at positive times. Keep the coefficients of any negative direction and evaluate it in the original data. Track null vectors before taking the quotient. With approximate data, bound the uncertainty in the quadratic form using [verify-numerics](../verify-numerics/SKILL.md).
3. Name a reconstruction theorem and match each hypothesis to the full hierarchy of Schwinger functions. Include mixed products, covariance, growth and clustering. For a continuum claim specify a common limit and which estimates survive it using [prove-uniform-bounds](../prove-uniform-bounds/SKILL.md).
4. Identify which operators localize in which regions. Check spacelike commutators and the energy-momentum spectrum in the same coordinates for all sectors. Challenge a proposed common cone with two fields of different limiting speeds. Test the fate of symmetry-breaking terms under a change of scale.
5. Report the finite verdict, the theorem hypotheses established, and the first missing step for each stronger claim. The [method and worked examples](references/method.md) separate reconstruction, locality and universality. For spectral weight in a specified state use [analyze-quantum-spectra](../analyze-quantum-spectra/SKILL.md).

## Try two positive times

Run the [scalar checker](scripts/reflection.py) from this directory with Python 3.10 or later. The [example](examples/example.json) gives a negative reflected norm. The second command changes just the last sample.

```sh
python3 -IB scripts/reflection.py examples/example.json
echo '{"times":[1,2],"correlator":{"2":1,"3":"3/4","4":"9/16"}}' | python3 -IB scripts/reflection.py -
```

The first returns `violated` with coefficients `[-3/4, 1]` and value `-1/16`. The second returns `positive_semidefinite` with one null direction. Both verdicts cover exactly the supplied finite scalar form. Continuum reconstruction remains open.
