---
name: analyze-stochastic-dynamics
description: Determine what persists after transients in a random process. Check recurrence, periodicity, stationary laws, absorption, eventual hitting and escape times under a specified transition law.
---

# What survives the transient?

Ask which observation would change the decision. A queue can clear eventually with probability one and still miss every useful deadline. A distribution can be stationary while a process started from a single state oscillates forever.

1. **Freeze the law.** Give the state, clock, initial condition, event, action rule and source of randomness. Include pending work and persistent shocks if they affect the next transition. Check conditional independence and time homogeneity. An adversarial list of possibilities supplies no probabilities.
2. **Find where mass can stay.** Trace positive transitions, classify transient states and closed communicating classes, then check each class's period. Report which classes the initial state can reach. Check a proposed stationary law by one exact update. Separate its existence, uniqueness and attraction from a chosen start.
3. **Fix the stopping rule.** Distinguish first entry, first return and uninterrupted residence. Assign target states and unreachable states their boundary values before solving. For a mean waiting time account for paths that never arrive. Use [finite reachability](../verify-computational-models/SKILL.md) for a deadline and [collective dynamics](../analyze-collective-dynamics/SKILL.md) for group persistence.
4. **Challenge apparent equilibrium.** Start on opposite sides of a bottleneck. Introduce a tiny escape probability where a transition was previously absent. Compare within-region relaxation, between-region passage and observation length. Preserve censored runs. A long plateau can be metastable. Check the [simulation against the modeled process](../test-simulation-fidelity/SKILL.md) before transferring a result.

Hand off the original law, event, starting state, closed classes, exact calculation or uncertainty, and the smallest change that breaks the conclusion. A guarantee against every permitted disturbance needs [viability analysis](../verify-system-viability/SKILL.md). See the [shared resilience study](../engineering-mode/references/resilience.md) for that distinction.

## Can repeated attempts guarantee success?

From this skill directory with engineering-mode installed alongside it, run

```sh
python3 -IB ../engineering-mode/scripts/science.py analyze-stochastic-dynamics examples/problem.json examples/evidence.json
```

In the [example](examples/problem.json), a trial succeeds with probability 1/2, permanently fails with probability 1/4 and retries otherwise. The eventual success probability is 2/3. Change the claim to `{"action":0,"unique":true}` in a copy. Two absorbing states refute it. See the [method](references/method.md) for the exact claim shapes and a periodic control.
