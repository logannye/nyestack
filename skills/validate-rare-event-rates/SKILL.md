---
name: validate-rare-event-rates
description: Determine whether biased or accelerated trajectories recover physical waiting times and rare transition rates. Check initial ensembles, first passages, recrossings, path weights, censoring and clock reconstruction.
---

# Recover the clock of a rare transition

Define basins A and B by observable criteria. State the starting distribution in A, the arrival rule in B, observation window, censoring and unit of physical time. Separate a first-passage distribution, an inverse mean time, a steady flux per population and an exponential hazard. Give an argument for any equality used.

1. **Specify the reference process.** Record its generator or time evolution, physical timestep and boundary handling. Distinguish an equilibrium draw in A from entry through its boundary or a quasi-stationary start. Use [stochastic dynamics](../analyze-stochastic-dynamics/SKILL.md) to derive hitting probabilities and times under a fixed law.
2. **Trace the change of law.** For path reweighting check support, initial density, jumps, residence factors, final survival and stopping rule through the measurement horizon. For splitting or resampling retain ancestry and branch weights. For an accelerated clock show how elapsed time transforms along each path. When a time-homogeneous chain speeds up every jump rate by the same factor c, multiply the sampled time by c to recover physical time. A changed relative branching probability generally needs more than a clock correction.
3. **Count reactive paths.** Record the last visited basin and resolve fast recrossings before counting another A to B transition. For a flux estimate use exposure in the corresponding source population. Check the stability of rates against moving a dividing surface and refining time resolution. Retain censored trajectories and distinguish zero events from evidence of a zero rate.
4. **Quantify uncertainty.** Compare the waiting-time law against direct dynamics where events are accessible. Test both tails and a known process with the same equilibrium distribution and different clock. Use independent starts or whole genealogies to estimate uncertainty. Check effective weight concentration and sensitivity to time cutoffs.

For the [physics workflow](../engineering-mode/references/physics.md), give the checker the basin definitions, [ensemble evidence](../validate-ensemble-sampling/SKILL.md), event and exposure ledger, path law, time conversion, estimate and uncertainty. Reopen on changes to acceleration or the stopping rule.

## Same occupancy, ten times faster

From this directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

Use a two-state continuous-time Markov chain with rates 2 and 3 per second. Multiplying both by ten preserves the stationary probability 3/5 in A. The mean time to B from A drops from 1/2 to 1/20 second. The script restores the reference mean only after checking both multipliers. This exact example assumes memoryless holding times.
