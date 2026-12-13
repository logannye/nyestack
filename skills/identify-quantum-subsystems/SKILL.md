---
name: identify-quantum-subsystems
description: Test whether proposed observables define tensor factors of a finite quantum system. Use for subsystem identification, commutants, gauge centers and entanglement relative to a choice of observable algebras.
---

# Which observables define the subsystems?

Two sets of measurements can commute because they both read the same classical label. To establish a split into independent quantum systems, check what each set generates and what both together leave out.

## Test a proposed split

1. Specify the physical Hilbert space, constraints, sectors and common orthonormal basis. Record which measurements or controls justify assigning each Hermitian generator to a side. Distinguish a physical restriction from a numerical truncation.
2. Form each complex unital algebra closed under adjoints. Check commutation **between** the two families. A single nonzero commutator entry rules out the proposed assignment. Within a side, noncommutation can be essential.
3. Compare the joint algebra with the full matrix algebra. Inspect the center of each side for sector labels and its commutant for degrees of freedom invisible to that side. If a constraint gives a shared center, state which sector or enlarged space a proposed remedy uses.
4. Report the dimensions, obstructions and physical assumptions. Check which alternative assignments fit the same evidence. Conjugating the observables while holding a state fixed can change its entanglement. A tensor split alone establishes neither spatial locality nor emergent geometry.

## Try two qubits

From this directory run the [finite checker](scripts/subsystems.py) on the [example](examples/example.json) with Python 3.10 or later.

```sh
python3 -IB scripts/subsystems.py examples/example.json
```

The two sides generate algebras of dimension four each. Together they span all 16 matrix directions, and `result.factor_dimensions` is `[2, 2]`. Remove the first generator from the right side. The two sides still commute, yet only eight directions remain and the right center has dimension two.

The [method and input guide](references/method.md) explains the criterion, failure cases, exact arithmetic and a change of factorization. Use [verify-numerics](../verify-numerics/SKILL.md) for uncertainty in approximate inputs and [develop-mathematical-theory](../develop-mathematical-theory/SKILL.md) for a generalization beyond the finite test.
