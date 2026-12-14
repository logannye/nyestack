---
name: analyze-dynamical-systems
description: Determine stability, attraction, invariant sets, switching behavior or bifurcations for continuous or discrete dynamics. Distinguish local linearization, finite trajectories and long-time guarantees.
---

# Decide what happens under repeated evolution

Name the state, evolution law, clock, forcing and allowed switching signals. Specify which initial conditions and perturbations the claim quantifies over. Bounded motion, convergence to a particular equilibrium, exponential decay, orbital stability and a distribution over long trajectories are different targets.

1. **Fix the invariant object.** Substitute the proposed equilibrium, cycle or invariant set into the original law. For a flow, justify existence through the claimed time and uniqueness where used. Include resets and transitions between modes. A local derivative applies only in the neighborhood where its remainder is controlled.
2. **Prove the trajectory stays in scope.** Choose an invariant sublevel set, trapping region or barrier. Prove inward flow or one-step containment on the whole relevant set. Include forcing and numerical defects. A stable linearization alone gives no global basin.
3. **Establish the long-time mechanism.** Give a monotone energy, contraction, return map or explicit nonconvergent orbit. Bound energy above and below against the desired distance. If decay can vanish away from the equilibrium, identify the largest invariant subset with zero loss before claiming attraction. At a parameter crossing, check the competing branches and conditions for a qualitative change.
4. **Challenge the transfer.** Try transient growth, switching order, boundary trajectories and longer horizons. For a numerical flow check the [equation error](../verify-differential-equations/SKILL.md) and the step map separately. For iteration across physical scales use [renormalization flow control](../control-renormalization-flows/SKILL.md). Report the basin, metric, rate, allowed signals, failure witness and open conditions.

## Check a common energy

From this directory with a matching sibling `engineering-mode` installation, run

```sh
python3 -IB ../engineering-mode/scripts/science.py analyze-dynamical-systems examples/problem.json examples/evidence.json
```

For the [shear map](examples/problem.json) the second basis vector grows in Euclidean norm in the first step. The [weighted metric](examples/evidence.json) still certifies at least 1/11 relative energy loss per step. Replacing it with the identity yields `unresolved`. A failed choice of metric does not prove instability.

The [checker](scripts/check.py) handles finite families of homogeneous linear maps or flows. See the [proof, switching assumptions and controls](references/method.md).
