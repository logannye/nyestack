---
name: analyze-scattering-amplitudes
description: Distinguish a scattering signal from a resonance claim. Use for partial waves, threshold cusps, channel unitarity, analytic sheets, pole searches and residues of scattering amplitudes.
---

# Test the analytic origin of a line shape

Name the measured channel, conserved quantum numbers and target claim. A peak, a singularity of an analytically continued amplitude and an assignment to a microscopic state require different evidence.

1. **Fix conventions.** Give invariant variables, channel thresholds, partial waves, incoming and outgoing states, normalization and open phase space ρ. For an elastic wave with S = 1 + 2iρT, check Im(1/T) = −ρ where ρ > 0 and T ≠ 0. For coupled channels test the matrix unitarity relation on the open subspace and account for omitted inelastic channels.
2. **Explain the real-axis data.** Fold amplitudes with phase space, interfering backgrounds and the [observation model](../validate-observation-models/SKILL.md). Compare pole, threshold, background and interference alternatives with identical selection and uncertainty treatment. Track the information lost when only intensities are measured.
3. **Specify the continuation.** Mark branch points and cuts, physical boundary values, left-hand singularities, and the momentum sign for each channel on every sheet searched. Justify the [analytic continuation](../justify-analytic-transforms/SKILL.md). Locate candidate zeros of the denominator and exclude a numerator cancellation. For a simple pole of N/D report N(zₚ)/D′(zₚ) in the declared variable. Convert the residue when switching variables.
4. **Challenge the interpretation.** Vary credible backgrounds, channel content, fit ranges and parameterizations. Follow poles, residues and uncertainties through these changes. Include systematic correlations and the [search over hypotheses](../control-statistical-error/SKILL.md). A failed numerical search leaves absence open without a domain argument.

Share the amplitude convention, fitted data, sheet map, searched domain, pole or alternative explanation and unresolved model dependence in the [physics workflow](../engineering-mode/references/physics.md). A claimed [low-energy match](../match-effective-theories/SKILL.md) must preserve the threshold structure.

## Threshold peak or nearby pole

Run the [example](scripts/example.py) from here with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

Use dimensionless E = k², physical k positive just above threshold and k = i√(−E) below. Let ρ = k and T = 1/(a − b k² − ik). With (a,b) = (1,0), |T|² peaks at E = 0 with a cusp from below. The only pole is k = −i, outside |k| ≤ 1/2. The intensity here is an amplitude diagnostic, before multiplying by phase space. With (a,b) = (5/4,1), k = 1 − i/2 gives a simple pole on the continued sheet and k-residue −1/2. Reflecting the candidate across the real axis fails. The script evaluates exact rational pairs for this family. It does not locate arbitrary poles from data.
