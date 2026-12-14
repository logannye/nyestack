---
name: test-simulation-fidelity
description: Check whether a simulator reproduces the consequential behavior of a specified procedure or system. Use for training environments, simulated agent tools, or digital twins when timing, permitted actions, visible information, state changes, or physical measurements need an independent reference.
---

# Test simulation fidelity

Name the decision the simulation supports. An operator practicing a handoff, an agent selecting a tool, and a planner predicting capacity can need different aspects of the same system to be faithful. Identify what each actor can observe, what actions they can take, and which discrepancies could change their choices. Include visual, sensory, or physical fidelity when the intended use depends on it.

Use `verify-computational-models` for a property of the mathematical transition system. Preserve the separate comparison with measured behavior.

## Establish an independent reference

Choose a dated procedure, standard, expert-adjudicated scenario, or measured trace collected under known conditions. Record its version, context, units, uncertainty, and scope. A documented procedure can establish how a workflow *should* behave. Observations are needed for a claim about how a real system *does* behave. If sources disagree, retain the disagreement and identify the claim that depends on resolving it. With only a product specification, report conformance to that specification and leave external fidelity open.

Derive the expected observations from this reference before replaying the simulator. Write a scenario with initial conditions, input events, actor, and observable result at each consequential checkpoint. Record approximations and unsupported conditions. For an exact procedure, define ordering and forbidden effects. For measurements, set tolerance from the use case and reference precision before seeing results. Where multiple outcomes are valid, define the accepted set. For a probabilistic claim, compare distributions on independent runs, preserve seeds for reproduction, and report sample size and uncertainty. A single seeded match establishes one replay.

## Replay through the interface people or agents use

1. Choose a resettable scenario and the real training interface or simulated tool API. Capture the state visible to each role, allowed and refused actions, externally visible effects, and recovery at the checkpoints. Keep side effects inside the simulator or its authorized test harness. Treat an engine-only test as evidence about the engine until the public path has been exercised.
2. For timed procedures, distinguish real elapsed time, simulated time, client display time, and the authority that advances the process. Define whether pause, disconnect, or restart freezes time. Drive the clock or replay timestamped events. Exercise immediately before and at a consequential deadline, including the specified order of simultaneous events. For an untimed procedure, advance by explicit actions or events and check their causal order.
3. Compare observations with the reference at each checkpoint. Identify the first consequential divergence and preserve the input history that produced it. A matching final state can conceal early disclosure, an illegal intermediate action, or a duplicate side effect. Keep absent telemetry distinguishable from an observed absence of the event.
4. Include a known-good trace and a sensitivity check for the fidelity claim. In an isolated fixture, substitute a plausible wrong transition, delayed signal, or time origin and confirm the replay detects it. Record whether the control changed the simulator, the harness input, or a saved trace. A trace-only control exercises the comparator.

### Example from a parcel-locker trainer

Suppose the training procedure starts a 30-second pickup window when a code is issued. Disconnecting the display leaves the window running. A scan exactly at expiry is refused. Start each trial from the same clean state.

| Trial | Events on the simulated clock | Expected learner-visible result |
|---|---|---|
| Ordinary pickup | Issue at 0, scan at 29 | The scan succeeds and the locker opens once. |
| Reconnect | Issue at 0, disconnect at 10, reconnect at 27, scan at 30 | The resumed display has three seconds left at 27. At 30 the scan is refused and there is no opening event. |

A trainer that resets the window on reconnect can look identical on startup and pass ordinary pickup. Replay the second trial and inspect both the display and opening events. This scenario checks the specified pickup procedure. Physical latch speed, accessibility, and transfer of learning would require different evidence.

Hand off the reference and simulator revisions, scenario inputs and rerun instructions, checkpoints with expected and observed values, first divergence, controls, and untested conditions. If implementation or operating access was outside scope, label the scenarios as a proposed test plan. A passing replay supports only the fidelity dimensions and conditions it exercised.
