---
name: control-renormalization-flows
description: Check whether a renormalization group map can be iterated on one domain. Test fixed point attraction, amplification, tuning and stability under bounded truncation errors.
---

# Can the renormalization step be repeated?

1. **Define one step.** Give the scale factor and direction, field normalization, coupling coordinates, domain and norm. Identify the exact transformation and the retained approximation. Use [lattice calibration](../calibrate-lattice-models/SKILL.md) to establish which runs belong to one physical family.
2. **Show the domain survives.** Bound each output on the whole domain. Include mixing, discarded interactions feeding back into retained ones and tuning errors. Prove the next state satisfies every hypothesis needed at the next step.
3. **Test attraction.** Bound differences in the same norm, including both directions of every coupling. A gain below one on a nonempty complete invariant domain gives a unique attracting fixed point there for an autonomous map. Locate relevant directions requiring tuning and check nonlinear terms along marginal directions.
4. **Transport uncertainty.** Give the accumulated error and its units. A bounded time-dependent error can leave the orbit oscillating. For a regulator limit, track [uniform bounds](../prove-uniform-bounds/SKILL.md) and control the omitted directions.
5. Report the map, box, smallest margins, gain, scope of convergence and first missing hypothesis. If a sufficient bound fails, identify the term to sharpen or a trajectory that actually violates the claim.

When several updates can be interleaved, use `analyze-dynamical-systems` to look for a common stability argument. A separate attracting metric for each mode need not control arbitrary switching.

## Try the polynomial checker

From this directory run the [checker](scripts/flow.py) on the [example](examples/example.json) with Python 3.10 or newer.

```sh
python3 -IB scripts/flow.py examples/example.json
```

For \(F(x)=(1+x^2)/4\) on \([-1/2,1/2]\), expect `certified` with gain `1/4`. The exact orbit converges. With errors up to `1/32` per step, the upper bound on the limit superior of the scaled distance to the fixed point is `1/12`. Change the defect to `"1/4"` in a copy. Expect `exact_only` because the box loses its safety margin.

See the [input format, proof and recovery examples](references/method.md) for diagnosing an inconclusive result.

See the [Lean proof](references/Flow.lean) and the [three-state example](../engineering-mode/references/physics-limits.md) for the scope of the formal results.
