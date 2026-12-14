---
name: verify-computational-models
description: Check a property of a computational model against its equations, transition rules, assumptions and bounds. Use for reachability, probabilistic model checking or transfer of model results to a simulator.
---

# Verify what the model actually implies

Specify the event in terms of observable states, time and units. “Entered failure by step ten” includes an earlier visit followed by recovery. Inspecting the last state alone can miss it.

1. Fix initial conditions, hidden state, update order, enabled actions, random law, parameter ranges and boundary behavior. State what a controller knows before each choice. Make the quantifiers over decisions and randomness explicit. Include deadlocks, illegal transitions and horizon zero.
2. Compare the model with a simpler independently derived limit or a fully enumerated instance. For state compression, prove the abstraction preserves the property in the needed direction. For an upper bound, cover every concrete behavior and account for approximation. Replay apparent violations against the concrete rules to exclude infeasible witnesses.
3. Choose the evidence by claim. Use [protocol verification](../verify-protocol/SKILL.md) for asynchronous safety and progress, [dynamics](../analyze-dynamical-systems/SKILL.md) for asymptotic stability and [differential equations](../verify-differential-equations/SKILL.md) for a continuous solution. Label simulation estimates with uncertainty. A finite horizon needs a tail argument before extrapolation.
4. Map states and updates to the implemented simulator. Vary a meaningful input and inspect the first discrepancy. For real-world validity, obtain an independent observation through [simulation fidelity](../test-simulation-fidelity/SKILL.md). Report the mathematical result, implementation correspondence and external validity separately.

## Expose a delayed failure

With engineering-mode installed alongside this skill, run from this directory.

```sh
python3 -IB ../engineering-mode/scripts/science.py verify-computational-models examples/problem.json examples/evidence.json
```

In one step, the direct action can hit state 2 with probability 1/4. With two steps left, going through state 1 raises the maximum to 3/4. Lower the ceiling to 1/2 and inspect the returned counterpolicy. See the [method](references/method.md) for the full assumptions.
