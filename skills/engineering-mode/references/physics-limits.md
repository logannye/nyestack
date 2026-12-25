# Can two convergent refinements hide different geometries?

Yes. With three diagonal quantum states, two distances can agree at every resolution while a third differs by at least \(1/32\) from level two onward. This example tests the distinction between convergence and identification. The iteration plays the role of refinement. It has no physical length scale.

From the repository root with Python 3.10 or newer, run

```sh
python3 -IB skills/establish-continuum-limits/scripts/three_states.py
```

The [driver](../../establish-continuum-limits/scripts/three_states.py) invokes three public checkers. With a global install, run that file from the installed `establish-continuum-limits/scripts` directory with its two sibling skills installed. The standalone calculators also work independently.

## 1. Control every step

Start at \(x_0=0\) and set \(x_{n+1}=(1+x_n^2)/4\). The [flow checker](../../control-renormalization-flows/SKILL.md) bounds the image by \(5/16\) on \([-1/2,1/2]\). At every level \(0\le x_n\le 1/2\). Factoring the difference gives

\[
 x_{n+2}-x_{n+1}=(x_{n+1}-x_n)(x_{n+1}+x_n)/4.
\]

The first step is \(1/4\), so \(0\le x_{n+1}-x_n\le (1/4)(1/4)^n\). The limit in the reals solves \(4x=1+x^2\) in the box, hence \(x_*=2-\sqrt 3\). The driver uses zero defect. An arbitrary bounded error per step can prevent convergence. For example a residual \((-1)^n\varepsilon\) with fixed \(\varepsilon>0\) cannot equal \(x_{n+1}-F(x_n)\) for a convergent orbit of a continuous map.

## 2. Decide what the measurements reveal

Use diagonal density matrices in a common basis. List the diagonal entries as

\[
 A=(1,0,0),\qquad B=(1/2,1/2,0),\qquad
 C_+(x)=(1/2-x,x,1/2),\qquad C_-(x)=(x,1/2-x,1/2).
\]

Each triple of entries is nonnegative and sums to one. For diagonal differences the singular values are the absolute entry differences. Half their sum gives the trace distance.

Reserve AC before comparing the two families. In each family AB and BC are exactly \(1/2\). The [metric checker](../../test-emergent-geometry/SKILL.md) gives \(0<AC\le1\) from these two pairs alone, over all metrics on three distinct labels. Both proposed readings are compatible. That interval need not be attainable under extra restrictions on the preparations.

Direct calculation gives \(AC_+=1/2+x_n\) and \(AC_-=1-x_n\). The measured pairs alone cannot distinguish the families. If the entire states were supplied, the third measurement would already be calculable.

## 3. Compare the two limits

The [limit checker](../../establish-continuum-limits/SKILL.md) uses just the absolute increment bound. The remaining radius is \(T(n)=(1/4)^n/3\) on either branch. Compare its outputs for the first three and four levels.

| Last level | Last value of \(x\) | Radius | What the enclosures imply |
| --- | --- | --- | --- |
| 2 | \(17/64\) | \(1/48\) | `inconclusive`. They overlap on \([143/192,145/192]\). |
| 3 | \(4385/16384\) | \(1/192\) | `disjoint_limits`. The lower endpoint for plus is \(37475/49152\). The upper endpoint for minus is \(36253/49152\). |

The recurrence gives more information. Because the sequence is nondecreasing, \(AC_+-AC_-=2x_n-1/2\ge1/32\) for every \(n\ge2\). This inequality carries to the real limits. A single independent measurement of AC with sufficiently small uncertainty can therefore distinguish the two proposals. Even exact metric data alone leave causal order and physical dynamics open.

## Formal checks and remaining premises

From the repository root use the absolute path to a Lean 4.37.1 binary.

```sh
python3 -B tests/check_physics_limits.py --lean "$(ELAN_TOOLCHAIN=leanprover/lean4:v4.37.1 elan which lean)"
```

- [Flow.lean](../../control-renormalization-flows/references/Flow.lean) proves the rational comparison recurrence for arbitrary step counts. It also proves the box and successive increment bounds for this exact orbit.
- [Tail.lean](../../establish-continuum-limits/references/Tail.lean) proves a telescoping estimate and the quantified Cauchy criterion for rational distances. The all-level step bound is an input.
- [ThreeStates.lean](../../establish-continuum-limits/references/ThreeStates.lean) proves the normalization and distance formulas for rational triples and the persistent separation under the stated orbit hypotheses. The combined check discharges those hypotheses and proves the orbit is Cauchy.
- [Metric.lean](../../test-emergent-geometry/references/Metric.lean) characterizes one-edge feasibility under a given rational metric upper bound. Applying it to the graph requires the shortest-path argument in the [method](../../test-emergent-geometry/references/method.md). Individual feasible intervals do not imply arbitrary joint feasibility.

The combined check verifies the level 3 endpoints and rejects the reversed ordering of their numerators. Real completeness, the trace-distance interpretation, polynomial derivative estimates, shortest-path construction and correspondence with Python have separate mathematical arguments or tests. The example supplies its states, comparison rule and iteration. An emergent spacetime claim still needs independently justified observables, physical calibration, control of omitted directions, uniqueness in the intended class and a derivation of causal structure.
