---
name: test-emergent-geometry
description: Test whether partial pair distances inferred from observables determine a finite metric. Find inconsistent paths, exact ranges for missing distances and held-out measurements that separate rival geometries.
---

# What geometry do the observations force?

A shortest path gives a candidate distance. Other metrics can reproduce the same readings and bring two points closer together.

1. **Define a point and a distance.** Name the preparations, probes or events, the state, units and the operational rule for comparing them. Trace any supplied coordinates, adjacency, tensor split or locality assumptions into the rule. Use [subsystem identification](../identify-quantum-subsystems/SKILL.md) when the assignment of observables to sites is itself in question.
2. **Freeze the evidence.** Choose the observed pairs and reserve diagnostics before fitting the conversion to distances. Test whether relabeling all points simply relabels the conclusions. Check whether selection of the observed pairs already reveals the proposed geometry. [Audit exposure](../audit-data-exposure/SKILL.md) if related measurements informed the choice.
3. **Look for rivals.** Check every measured edge against shorter paths. For each missing distance, give the whole feasible range and identify a measurement that would distinguish two completions. Evaluate the reserved readings individually and together.
4. Report which distances are forced, which input assumptions supplied structure and what still needs testing. Euclidean embedding, causal order, physical locality and a continuum limit each require further evidence.

## Try a three-point example

From this directory run the [checker](scripts/geometry.py) on the [example](examples/example.json) with Python 3.10 or newer.

```sh
python3 -IB scripts/geometry.py examples/example.json
```

With AB and BC both 1, AC can take any value in \((0,2]\). The held-out 1 is compatible. Change it to 3 in a copy and rerun. A shorter path now excludes the reading. Both runs return `ambiguous` for the observed graph.

See the [method and input guide](references/method.md) for a construction from quantum observables, the sharp bounds and a case where a missing distance is forced.

See the [Lean proof](references/Metric.lean) and the [three-state example](../engineering-mode/references/physics-limits.md) for the scope of the formal results.
