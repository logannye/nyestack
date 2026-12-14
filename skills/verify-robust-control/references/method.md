# Robust state and command bounds

Use the [shared linear model](../../engineering-mode/references/cybernetics.md). The claim has two fields. `invariant` predicts whether **both** limits hold for the whole box. `vertices` lists zero to 15 additional objects with exactly `A` and `B` of the nominal dimensions. The nominal pair is always vertex zero. Allow the plant to take any convex combination of these pairs at every tick. Keep C, K, timing, and all bounds fixed. The [evidence](../examples/evidence.json) requests complete recomputation with `{"recompute":true}`.

## What is proved

Every initial state (and each history element at delay one) may independently occupy the whole symmetric state box. Every allowed disturbance and observation error is possible at each step. A positive result means that all commands meet their bounds without clipping and every successor stays in the box indefinitely at sampled times. A negative result exhibits an allowed initial condition and input causing a violation at the first step. The checker compares that result with the requested Boolean. A verified negative claim therefore carries a violation.

For a row r on a box of radii b, the largest absolute value is Σ |rᵢ| bᵢ. The triangle inequality gives the upper bound and choosing each coordinate with the sign of its coefficient attains it. Work row by row because different faces may require different inputs.

| Quantity | Row blocks | Input order |
|---|---|---|
| Command | −KC, −K | measured state, v |
| Next state, current reading | A−BKC, −BK, I | x, v, w |
| Next state, stale reading | A, −BKC, −BK, I | x, previous x, v, w |

Combine coefficients of the same state before taking absolute values. At fixed inputs every row is affine in the joint plant pair. The triangle inequality bounds its absolute value at any mixture by the largest vertex result. Check the actuator separately. At delay one, the other successor block copies the current state, already in bounds. Induction closes the guarantee. Equality passes.

`state_by_vertex` follows the declared order. `state_max` and `action_max` are componentwise peaks. Subtract each peak from its same-unit radius for headroom. A `violation` names a zero-based vertex and component. Its `v` is the error on the reading used now. If a command is illegal, the reported `next` uses the raw command for diagnosis. A clipped implementation needs its own dynamics.

## Controls and limits

For the example, the nominal next-state peak is 1 + 1/8 + 1/4 = 11/8. At A = 7/4 it is 15/8. The command peak is 17/8. Reducing the command limit to 2 breaks the promise even though both state rows pass.

This exact result concerns free initial histories, rectangular errors and the supplied convex hull. A specified prehistory, correlated disturbance, nonlinear plant, switching delay, uncertain measurement map, or intersample limit requires a fresh argument. A preserved box can contain a nondecaying orbit.
