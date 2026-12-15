---
name: analyze-orbits-and-recurrence
description: Determine hitting, return times, periodicity and exceptional orbits of an iterated map or flow. Distinguish every initial state from almost every one under a specified invariant measure.
---

# Determine which orbits return

State the phase space, map or flow, clock, admissible starts and target set. Specify whether time zero counts. A first hit, return to a set, exact return to the start, return arbitrarily close and positive limiting frequency each require different evidence. For stability under perturbations use [dynamical systems](../analyze-dynamical-systems/SKILL.md).

1. **Check the orbit exists.** Prove forward invariance, specify singularities and account for any escaped or undefined iterates. For a return map show that the section is reached and that successive return times represent the original clock. Record tangencies and missing returns.
2. **Choose the quantifier.** For a measure claim check invariance and the hypotheses of the recurrence or averaging theorem. State the exceptional set and the measure under which it is null. Do not promote a typical orbit to all starts. For a universal claim test fixed points, short cycles, invariant subsets and boundary starts.
3. **Produce a mechanism.** A descent proof needs a well-founded quantity decreasing within a proved finite number of steps from each eligible state. For a finite deterministic map, retain the transient prefix and first cycle and verify each edge including the closing one. For a claimed exact period rule out shorter returns. A repeated observation can hide distinct states.
4. **Check coverage.** Use [finite search verification](../verify-exhaustive-search/SKILL.md) if the result depends on complete enumeration. Explain any transfer to larger moduli or to a limit. For random transitions analyze [the stochastic process](../analyze-stochastic-dynamics/SKILL.md) under the specified law.

Return the invariant domain, quantified conclusion, witness orbit or measure, exceptions and remaining starts in the [mathematics workflow](../engineering-mode/references/mathematics.md). Partition starts only after fixing the map. When joining partial traces match full state and elapsed time, and ensure no boundary transition disappears between workers.

## A proper basin with full measure

Iterate x ↦ 2x modulo n. Hitting zero permits time zero. Returning to the start requires a positive time. The point mass at zero is invariant because zero is fixed. Under this law almost every orbit hits zero for every n.

From this skill directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

Modulo 8 every start reaches zero in at most three steps and only zero returns to its start. Modulo 12 the orbit from 1 goes to 2, then cycles between 4 and 8. Exactly the multiples of three hit zero, since 12 divides 2^k x for some k precisely when 3 divides x. The invariant point mass overlooks that cycle entirely.
