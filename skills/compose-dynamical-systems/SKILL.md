---
name: compose-dynamical-systems
description: Connect dynamical components through ports, resolve simultaneous signal equations and account for stocks, flows and delays. Use when wiring can create an algebraic loop, an ambiguous next state or a conservation error.
---

# Do the pieces define a system?

Choose a boundary and a quantity to follow through it. In a producer and reviewer pair, work in transit belongs somewhere at every instant. Count it once, including at startup, reset and the last tick of the observation window.

1. **Name the ports.** Record each component's state, required inputs, outputs and equations. Give each connection a source, a destination, units, sign, clock and sampling phase. Separate amounts from rates. Freeze external inputs and identify every shared constraint, such as a resource that two components both assume they can consume.
2. **Resolve one instant.** Distinguish a current read from a held value. Solve direct feedback equations simultaneously. Report a unique assignment, conflicting equations, or two legal assignments for the same inputs. Ask which outputs or future states change between assignments. A chosen evaluation order can silently introduce a delay.
3. **Advance the clock.** Give every delay an initial value, a read time, a write time and reset behavior. Update coupled stocks from the same snapshot. Account for transfers, external sources, losses, rejected arrivals and outstanding obligations. Check individual destinations as well as the total.
4. **Challenge the connection.** Inject one unit, then try zero input, a closed boundary, a saturated sink and a delayed connection. Compare against an independently traced execution. For a hybrid model inspect both sides of each guard and specify which event wins a tie. Use [simulation fidelity](../test-simulation-fidelity/SKILL.md) to check the abstraction against an external process.

Return the equations, boundary ledger, clock, initial state, distinguishing trace and unresolved assumptions. Route [joint guarantees](../compose-guarantees/SKILL.md), [stability](../analyze-dynamical-systems/SKILL.md) and [indefinite safety](../verify-system-viability/SKILL.md) separately. Even a unique and balanced update can empty the wrong queue.

## Follow a delayed handoff

From this skill directory with a matching sibling engineering-mode installation, run

```sh
python3 -IB ../engineering-mode/scripts/science.py compose-dynamical-systems examples/problem.json examples/evidence.json
```

The [example](examples/problem.json) begins with five queued units and one in transit. Two units depart, and three new units enter transit. The next queue contains four units. The new total is seven. In a copy, remove the declared inflow by changing `boundary` to `[0,-1]`. The equations still have a unique solution, yet the checker reports three unexplained units.

See the [exact equations and limits](references/method.md) and the [resilience study](../engineering-mode/references/resilience.md).
