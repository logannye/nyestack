# Verify a regulation decision

Use a frozen [system](../../engineering-mode/references/cybernetics.md) and a separate claim. Supply exactly `{"search":true}` as [evidence](../examples/evidence.json). The [checker](../scripts/check.py) recomputes the decision. An investigator cannot narrow the admissible inputs in the evidence.

Both formats require a Boolean `possible`. True asserts that some deterministic policy succeeds on every allowed case. False asserts impossibility within the stated control class. A verified impossibility is useful evidence for redesign. A refutation gives the opposite result. Review the report and its scope before acting.

## Finite safety game

Use a finite system and a claim such as `{"horizon":2,"possible":true}`. The horizon counts actions from 0 to 32 inclusive. The initial state and every successor through that horizon must be safe. Each tick, the controller sees the current observation label, remembers the full earlier observation and action history and chooses an action. The environment can choose any listed successor after that choice. To represent forbidden commands, include a transition to an unsafe state. To represent stale readings, encode the sensor memory in the hidden state.

For the [queue example](../examples/problem.json) actions 0 and 1 send the spare to coding and review respectively. Capacities for action a are (2 − a, 1 + a). Compare each pair of task counts against both capacity pairs. Arrival at state 4 means every deadline was met. Reaching state 5 means a missed deadline. Both are absorbing. Extending this model's horizon adds no new arrivals.

### Why the recursion decides existence

A belief B contains all states consistent with the observed history. Start by partitioning the initial states by observation. A belief containing any unsafe state loses immediately. Every other belief wins with zero actions left. With h positive, test each action a on **all** states in B. Take the union of their successors under a and partition that union by observation. An action wins exactly when every resulting belief wins with h − 1 actions left.

Necessity follows because each member of B can occur on the same observable history. Any legal policy must select the same action there. Every nonempty successor group corresponds to at least one possible continuation. For sufficiency, choose a winning action and follow the corresponding winning policy after seeing the next observation. Induction on h establishes both directions. This explains why two histories with the same belief and remaining time may reuse a decision. All initial groups must win. The model assumes the transition relation captures all dependence on earlier events.

For one action the recursion reduces to testing a common safe action per group. For the [Lean proof](Regulation.lean), supply every initial state, every label those states can produce and the full action list. The predicate `allows` must check current safety and every admissible successor. The theorem `Regulation.policy` connects the one-step Boolean criterion to a policy on those labels. The encoding, executable search and application mapping need separate checks. An obstruction can require more than two states. For example, the acceptable action sets {0,1}, {1,2} and {0,2} have no common element.

### Reading the certificate

A row gives `remaining`, `states` and their shared `observation`. Use (remaining, sorted states) as the key. Rows may be shared by several histories. Indices start at zero.

- A winning `policy` covers every initial group and every successor group of each selected `action`. Safe leaves need no action. To run the policy, maintain the set of possible states using only past actions and observed labels.
- A losing `obstruction` starts at one losing initial group. An `unsafe` index identifies an immediate violation. Otherwise `replies[a]` names a possible next observation whose group loses under action a. Reconstruct that group from the original transitions. Different actions can require different counterexamples.

The checker solves at most 2,048 distinct belief and time pairs, each with at most eight actions on 16 states. Every action considers at most 256 successor entries. A certificate may have up to 512 rows. Exceeding either search or output bound gives `unresolved`. A shorter horizon changes the question. Even 32 successful ticks leave a longer run open.

## One-step linear menu

For a linear system with zero observation delay, replace the finite claim with a list of admissible state and measurement error cases and a fixed menu of commands. For example, take scalar A = 3/2, B = C = 1, state radius 2, command radius 3 and process disturbance radius 1/4.

```json
{
  "cases": [{"x": [-2], "v": [0]}, {"x": [2], "v": [0]}],
  "menu": [[2], [-2]],
  "possible": true
}
```

Supply 1–64 cases, each with just `x` and `v`, and 1–32 command vectors. Use the system's exact rational vector conventions. States and measurement errors must lie in their declared boxes. Group cases by exact equality of Cx + v. An action u must respect every command limit. For each case in the group and each state coordinate i, require

```text
|(Ax + Bu)[i]| + disturbance[i] <= state[i].
```

This condition is exact for the whole independent process disturbance box. At a failing coordinate, choose the endpoint with the same sign as the undisturbed next value and set other disturbances to zero. Equality is allowed. In the example the two observations require different commands. Shrinking the menu to [[1],[-1]] fails even with distinct observations. The process disturbance can push the next magnitude to 9/4.

Policy entries give the case indices, exact observation and a zero-based menu index. On failure the obstruction supplies one blocker per menu entry in order. An `action_axis` means the command itself exceeds a limit. Otherwise `case`, `state_axis`, `w` and `next` identify the violation. The search allows any choice from the menu given the observation. The shared system's K plays no role here. This proves nothing about unsampled states or measurement errors, commands outside the menu, precision of a real sensor, or a particular gain.
