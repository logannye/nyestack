---
name: audit-fermion-algebra
description: Check fermionic creation and annihilation operators, anticommutators, hopping signs, adjoints and particle number sector leakage in a finite occupation basis.
---

# Does this fermion identity survive on every intended state?

A hop from mode 0 to mode 2 has opposite signs depending on whether mode 1 is occupied. Checking only the one-particle sector misses this distinction.

## Trace a sign through the whole product

1. Fix the order of modes and creation operators defining the basis. State the vacuum, charge per mode, boundary phases and which input states the claim covers. Reordering occupied modes can change a basis vector's sign.
2. Read each word from right to left. Count occupied lower modes **after each previous step**. An odd count reverses the sign. A forbidden creation or annihilation kills the entire term.
3. Keep intermediate states outside the input sector. Add amplitudes ending at the same state before checking leakage. To test an identity, compare **all** outputs for each allowed input. A projection on both sides can hide a difference.
4. Report a failing source, target and both amplitudes. For a match, record the exact finite scope. Before a spectral calculation, check Hermiticity and whether the sector reduces the operator. Use [analyze-quantum-spectra](../analyze-quantum-spectra/SKILL.md) for energies and spectral weight.

## Try a hop over an occupied mode

From this directory run the [occupation basis tool](scripts/fermions.py) on the [example](examples/example.json) with Python 3.10 or later.

```sh
python3 -IB scripts/fermions.py examples/example.json
```

In `result.action` the entries `[6,3,"-1"]` and `[3,6,"-1"]` describe opposite hops. Each triple gives the target mask, source mask and amplitude. Bit zero represents mode 0. Set `particles` to 1 to see both amplitudes become positive.

The [method and input guide](references/method.md) gives the proof, a canonical anticommutation check and an example where projecting early erases a product. The tool accepts real rational coefficients on up to eight spinless modes. Use [develop-mathematical-theory](../develop-mathematical-theory/SKILL.md) to extend an identity beyond the checked domain.
