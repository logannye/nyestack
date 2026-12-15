---
name: bound-inverse-problems
description: Bound what observations determine about an unknown state or functional. Use feasible sets, null directions and compatible witnesses for ill-posed inverse problems, uncertain forward operators and partial identification.
---

# Find all values the data permit

Name the target g(x) and its units before choosing a reconstruction. For dynamic input and output models use [system identification](../identify-system-dynamics/SKILL.md) to define the experiment. For a survey take the [recorded observation law](../validate-observation-models/SKILL.md) including its normalizer.

1. **Define compatibility.** Specify admissible states, nuisance parameters, boundary conditions, operator F and an error region D for the data. Keep x if there exists an allowed nuisance θ with F(x, θ) in D. Preserve joint constraints on θ across records. Distinguish a deterministic error budget from a simultaneous confidence region and state its coverage. List any restrictions introduced by a prior, penalty or truncation.
2. **Search for ambiguity.** Try a feasible perturbation in a null space, an approximate singular direction scaled to the uncertainty, or two distant branches of a nonlinear map. Replay both states through the original operator. Distinct states refute uniqueness of the state only. To refute identification of g they must differ in g.
3. **Enclose the target.** Minimize and maximize g over the entire compatible set. A feasible pair supplies attained values. A relaxation containing every compatible case gives outer bounds. For a sharp endpoint exhibit attainment or an approaching sequence and a matching bound. A disconnected set can have unattainable interior values. Use [optimization certificates](../certify-optimization/SKILL.md) and [lift the result](../lift-computational-certificates/SKILL.md) across discretization and model changes.
4. **Check instability.** Widen the error region and verify nested bounds. Change regularization separately. If compatibility is empty, investigate model mismatch and calibration. If a search fails without a certificate, leave feasibility open.

For the [physics workflow](../engineering-mode/references/physics.md), pass the forward model version, quantifiers, assumptions, witness states with residuals, outer bounds and remaining gap to an independent checker. A changed noise region or admissibility condition requires a new check.

## One datum, two targets

From this directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

On the unit square, x + y = 1 fixes the sum at 1 but allows x from 0 to 1. Intersect the four box edges and two strip boundaries in pairs and retain feasible intersections. Every nonempty compact polygon here has vertices, including a single point or a segment. A linear target attains both extremes there. The rational computation applies to this class only.

The [survey proof](references/Survey.lean) uses a different observation. Given an exact 4 to 1 ratio of expected detections, efficiencies 1 and p/q in [1/4, 1/2] respectively, and positive integer population weights a and b, the compatible pairs satisfy b ≤ a ≤ 2b. A realized count ratio alone does not supply that premise.
