---
name: analyze-strategic-interactions
description: Test whether a participant can profit by deviating while others hold their strategies fixed. Use for Nash equilibrium, coordination, congestion, public goods, bargaining or mechanism incentives and their cost to collective welfare.
---

# Would anyone break the agreement?

Start with a concrete proposal and the cheapest way for one participant to undermine it. A scheduler may perform best when everyone batches requests. Each client may still prefer to demand immediate service.

1. **Define the game.** List participants, timing, observations, commitments and legal alternatives including exit. Freeze how choices determine outcomes, private payoffs and a separate social objective. Include delays, effort, transfers and effects on outsiders. If one policy faces a fixed environment, use [sequential decisions](../evaluate-sequential-decisions/SKILL.md).
2. **Try every unilateral change.** Hold the others' strategies fixed. Recompute consequences, including congestion and any contractual responses. For each player return their largest gain over staying, with a concrete action for a profitable deviation. Record ties. One profitable change refutes pure Nash equilibrium. Dominance requires testing the action against *every* opponent profile.
3. **Price the coordination problem.** Find the best feasible social outcome independently. Test its incentives too. Seek a second equilibrium, a profitable joint switch or a participant harmed by the proposed repair. If changing a fee or allocation rule, repeat both analyses and account for who receives the transfers. Document the utility units before comparing gains across players.
4. **Challenge the assumptions.** Vary uncertain costs and information rights. In a reporting mechanism spell out types, beliefs, messages and the alternatives each type can actually choose. Distinguish a best response to fixed reports from a guarantee of truthful reporting. For a public score that changes the next population, study [observer effects](../study-observer-effects/SKILL.md).

Report the game, candidate, comparisons covered, decisive witness, welfare gap and unresolved alternatives. To predict which outcome occurs, specify an [update rule](../model-agent-interactions/SKILL.md) and test the [resulting dynamics](../analyze-collective-dynamics/SKILL.md). See the [adaptation guide](../engineering-mode/references/adaptation.md) for combining checks.

## Would both clients wait?

In the [example](examples/problem.json) action 0 batches and action 1 requests immediate service. Run from this skill directory with a matching engineering-mode installation.

```sh
python3 -IB ../engineering-mode/scripts/science.py analyze-strategic-interactions examples/problem.json examples/evidence.json
```

Both demand immediate service at `[1,1]`. Neither gains by switching alone. Welfare is 2 against 10 for joint batching. In a copy change only the profile to `[0,0]` and replay. Player 0 can earn 5 instead of 3 by switching to immediate service. See the [method](references/method.md) for exact coverage and a coordination control.
