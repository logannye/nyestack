---
name: design-feedback-control
description: Construct a feedback law from a target response and available measurements. Check closed-loop dynamics, sign, sampling, delay and nominal stability. Use verify-robust-control for hard limits under disturbances.
---

# Design a feedback law

Start with the response that matters. Name the measured output, reference, units, clock, admissible commands and how quickly an error must decay. A stable response can still overshoot a hard limit.

1. **Locate the decision.** Draw the path from the sensor timestamp through estimation, computation, transport, actuation and the next measurement. Write the plant and controller equations separately. Include their initial states, delay buffers, resets and update order. Check [model identification](../identify-system-dynamics/SKILL.md) and [information sufficiency](../verify-regulation/SKILL.md) where the design depends on them.
2. **Choose the simplest law that could work.** Compare an existing or constant action against static feedback. If hidden state matters, justify the observer and its initial error. If persistent offsets matter, check the equilibrium before adding integral action and a recovery rule for saturation. For predictive control include the online solve deadline, the next feasible plan and the action on failure.
3. **Close the loop independently.** Substitute the actual law into the plant. Reconstruct the response to a basis state, a reference change and an extra sample of delay. Check every internal mode, including modes hidden from the recorded output. For nonlinear models identify the basin warranted by the [stability argument](../analyze-dynamical-systems/SKILL.md).
4. **Challenge the transfer.** Check the implementation's sign, scaling, quantization and timing against the derived step. Record the first mismatch. Pass the frozen law and all consequential uncertainty to [robust control](../verify-robust-control/SKILL.md) before making constraint claims.

Return the implementable law, assumed information, nominal response, evidence for decay, failed alternatives and conditions requiring redesign.

## One late measurement

With engineering-mode installed alongside this skill, run from this directory

```sh
python3 -IB ../engineering-mode/scripts/science.py design-feedback-control examples/problem.json examples/evidence.json
```

In the [example](examples/problem.json), x′ = (3/2)x + u and u = −x give x′ = x/2. To construct the gain, replace the claim in a copy with `{"mode":"synthesize","target":[["1/2"]],"feasible":true}` and use the same [replay request](examples/evidence.json). Freeze the resulting gain in the system and verify it separately.

For a control, set `delay` to 1 and the verification target to `[["3/2",-1],[1,0]]`. The actual map matches, but the two roots now have modulus one. See the [method and certificate limits](references/method.md).
