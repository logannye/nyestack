---
name: study-adaptive-systems
description: Determine which behaviors a learning or rewiring rule can generate within a persistent agent or system. Use for endogenous policy switches, memory effects, changing objectives and feedback between behavior and network structure.
---

# Can the learner generate that switch?

A scheduler alternates routes as links open and close. Holding a route for one extra tick causes a missed delivery in a stress test. Can the deployed update actually hold that route under the same conditions?

1. **Follow a persistent unit.** Name what learns, what remains the same across ticks, and the observable at risk. Trace one update from observation to action, environmental response, retained information and changed decision rule. Use [evolutionary dynamics](../study-evolutionary-dynamics/SKILL.md) when replacement can explain the aggregate change.
2. **Recover the joint state.** Record the environment, policy, memory and topology. Include any changing learning rule, objective, delayed signal and clock phase needed for a unique next step. Specify when a new link can first carry traffic. Find two histories with the same visible state and compare their next updates before [discarding history](../verify-coarse-graining/SKILL.md).
3. **Separate the mechanisms.** Freeze the initial condition, event, time scale and update order. Run the intact rule, clamp policy alone, then clamp topology alone. Let every other variable respond. Force a suspect policy sequence separately. At the first disagreement show the observation, learner's proposal and imposed switch. Check the return to the start of a repeating sequence too.
4. **Check the consequence.** Include the transient and tick zero. Reproduce a violation under the original dynamics or identify exactly which intervention made it possible. Vary initial memory and relative update rates. Replay the decisive transition on an independent implementation. For random updates specify support and probabilities separately and use [stochastic dynamics](../analyze-stochastic-dynamics/SKILL.md).

Return the update timeline, reachable witness or invariant, matched controls, first discrepancy and scope of transfer. Use [training dynamics](../study-training-dynamics/SKILL.md) for optimizer behavior, [dynamical systems](../analyze-dynamical-systems/SKILL.md) for stability and the [adaptation guide](../engineering-mode/references/adaptation.md) for mixed questions.

## A failure caused by forcing

With matching engineering-mode installed alongside this skill, run from this directory

```sh
python3 -IB ../engineering-mode/scripts/science.py study-adaptive-systems examples/problem.json examples/evidence.json
```

The [example](examples/problem.json) alternates the policy and link together. The joint period is two even though the environment stays at zero. In a copy replace the claim with `{"safe":[0]}`. Either clamp causes an exit at tick two. Now try `{"force":[0,1,1],"realizable":true}`. The checker refutes that claim at tick two. The imposed extra hold causes a failure at tick three. See the [method](references/method.md) for the clock, evidence and limits.
