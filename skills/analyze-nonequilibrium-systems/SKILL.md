---
name: analyze-nonequilibrium-systems
description: Detect circulation and broken time reversal in steady processes. Check stationary flux, detailed balance, hidden probability currents and which directionality a sensor can reveal.
---

# Can a steady population hide motion?

Three queues can hold equal numbers of tasks every minute while work circulates in one direction. Start with the ordered transfers. Keep direction, time unit and resolution attached to every number.

1. **Fix the experiment.** State whether you observe events, snapshots or time averages. Identify the state needed for a transition law, including hidden drivers, external schedules, boundaries and clock phase. Specify the time reversal. Reversing a trajectory can require reversing momenta or the drive. Use [stochastic dynamics](../analyze-stochastic-dynamics/SKILL.md) for recurrence, uniqueness and convergence.
2. **Verify stationarity first.** Compare the mass entering each state with its starting mass. A residual can reflect an unmodeled transient or an open boundary. Balance missing sources and sinks before interpreting steady currents. A mixture of closed classes can be stationary without describing the occupancy of one trajectory.
3. **Compare ordered pairs.** Weight each transition by its source occupancy. Tabulate forward, backward and signed net fluxes. Verify antisymmetry and conservation. Follow a nonzero flow around a cycle. Flip the drive, set a symmetric control and retain edges lacking a reverse move.
4. **Test the observation.** Sum directed fluxes by recorded label pair. Compare before and after aggregation and resampling. Resolve a hidden state or measure another channel. Try longer words with [predictive complexity](../measure-predictive-complexity/SKILL.md). Check [coarse-graining](../verify-coarse-graining/SKILL.md) before treating labels as Markov states. For sampled data quantify dependence, finite counts and selection across lags.
5. **Bound the claim.** Return the reversal, witness edge, information lost and strongest rival explanation. Probability per tick alone cannot determine heat or work. A thermodynamic claim requires a reservoir model, units, hidden exchanges and justified rate relations. Handle zero reverse rates explicitly and use [certified bounds](../certify-numerical-computation/SKILL.md) for logarithms.

## Inspect a rotating signal

From this directory with engineering-mode installed alongside the skill, run

```sh
python3 -IB ../engineering-mode/scripts/science.py analyze-nonequilibrium-systems examples/problem.json examples/evidence.json
```

The [uniform three-site example](examples/problem.json) has current 1/6 from 0 to 1. The binary sensor sees equal fluxes in both directions. In a copy give each site its own label with `"symbols": [0, 1, 2]`. The claim about visibility now fails. See the [method](references/method.md), [binary balance proof](references/Currents.lean) and [shared ring study](../engineering-mode/references/organization.md).
