---
name: evaluate-sequential-decisions
description: Evaluate a policy or controller when actions affect later observations and rewards. Use for off-policy evaluation, sequential support gaps, delayed costs and feedback in control.
---

# Would a different policy improve the whole trajectory?

Fix the initial population, incumbent and candidate policies, decision times, horizon, discount and stopping rules. Specify the observations available before each action. Include overrides, actuator limits, delays and fallback actions. Define the return, a meaningful gain, and hard constraints separately. Look for an action that increases the recorded reward while degrading the intended outcome.

## Recover the value of a policy

1. Trace a trajectory from initial conditions through actions, state changes, rewards and termination. Distinguish termination from a truncated log. If a compressed state merges histories with different future responses, retain history or justify a model for the hidden state. For a controller, stress disturbances, saturation and delayed feedback. Check stability and constraint violations over the claimed operating range separately from average return.
2. Recover the logging policy's conditional action probabilities at each history, including overrides. Justify consistency, comparable initial conditions and dynamics, and absence of hidden causes of both action and future outcomes given recorded history. Use `identify-causal-effects` for disputed assumptions. For discrete actions, require positive logging probability for each action the target uses at each history it can reach. Distinguish a prohibited action from an unobserved rare draw. An action seen elsewhere can have zero probability exactly where the target needs it.
3. With support and the same starting distribution, check [importance weighting](https://proceedings.mlr.press/v48/jiang16.pdf) on a small enumerated case. Multiply target-to-logger action probability ratios through each reward time, weight that discounted reward, sum and average over episodes. Replay the logger as its own target. Compare with a backward calculation of immediate reward plus discounted continuation value under the target. Report weight concentration by horizon, sensitivity to clipping and dependence on any fitted model.
4. At the first unsupported action on each branch, retain earned rewards and bound the remaining discounted return using defensible limits. Weight those bounds by the probability of reaching that action under the target. Count each path once. If this probability is uncertain, propagate that uncertainty too. [Extrapolation](https://arxiv.org/abs/2006.09438) needs its own assumptions. Restricting the policy to supported actions changes the question.

Report the value difference, support gaps, constraints, sampling uncertainty across independent units and sensitivity to reward choice. Separate policy selection from evaluation. If credible values straddle the decision threshold, identify the smallest missing observation or authorized experiment that would settle it.

## Should inspection lead to automatic approval?

Run the [offline example](scripts/example.py) from this skill directory with `python3 -IB scripts/example.py`. The exact synthetic logger processes half the items directly for a mean reward of 11/20. It inspects the rest at a cost of 1/10. Three quarters of inspected items are clear. The logger approves a third of clear items and sends all remaining inspected items to review.

Always inspecting and approving looks worth 7/10 after normalizing over matched trajectories. That drops every flagged item. The weight for a clear approval is 2 × 3. It recovers only 3/4 of the target probability. A flagged approval could earn anything in [0, 1], so net value ranges from 1/2 to 3/4. Either ordering against direct processing fits the log. Approving clear items and reviewing flags has full support and earns 3/5. At an inspection cost of 3/20 this gain disappears. These values cover the specified two decisions and exact probabilities only.
