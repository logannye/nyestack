---
name: study-post-training
description: Determine whether supervised fine-tuning, preference optimization or reinforcement learning improves a policy on the intended outcomes. Check reward overoptimization, preference evidence and regressions.
---

# Check what the policy learned to optimize

Name whose preferences matter, the behavior they want and the failures they cannot tolerate. Choose an independent outcome, a minimum useful gain and limits on regressions before looking at checkpoints. A better fit to recorded preferences leaves open what the policy will generate on fresh requests.

## Trace the training signal

- Follow one example from prompt and candidate generation through labeling, filtering and the loss. Record which policy produced each response, available alternatives, ties, omissions, rater disagreement and sampling weights. Check whether training pairs cover the behavior of the updated policy. Trace shared prompts, teachers and judges with `audit-data-exposure`.
- For [direct preference optimization](https://arxiv.org/abs/2305.18290), reconstruct the chosen and rejected response log probabilities relative to the frozen reference. Check response masks, truncation, the sign of the margin and the effect of swapping the pair. For reinforcement learning, trace actual rollout probabilities, reward components, penalties and advantages through a policy update. Use `study-training-dynamics` for a discrepancy.
- Start from a common checkpoint. Keep the starting policy, a credible supervised baseline and a simpler control such as training on preferred responses alone. Match access to labels, rollout budgets and tuning opportunities where possible. Compare at fixed decoding and search settings. Use `evaluate-reasoning-agents` if tools or search changed.

## Challenge an apparent win

Track training reward, distance from the reference and independent outcomes as optimization increases. Test [reward overoptimization](https://arxiv.org/abs/2210.10760) by checking high-reward errors on new policy outputs. Probe length, confidence and formatting independently of correctness. Compare correct refusals with unnecessary refusals, and check retention of earlier capabilities.

Use fresh paired prompts, hide policy identity and counterbalance order. Record wins, ties, losses, invalid outputs and missing judgments by group. Check rater consistency and compare with verifiable outcomes where available. Use `validate-benchmarks` for judge errors. Select checkpoints on development evidence and confirm the frozen choice on untouched prompts across independent runs.

Return the supported policy change, tradeoffs, first failed criterion and groups with unresolved evidence. Withhold a recommendation when reward improves but the required outcome deteriorates.

## Does stronger optimization help?

Run [the example](scripts/example.py) from this directory with `python3 -IB scripts/example.py`. For 2 + 3 the initial weights for “4”, “5” and “Certainly 4” are 6, 3 and 1. A flawed reward gives them 0, 1 and 2 points. Multiply each weight by a factor raised to its reward, then normalize. Compare one draw against an independent starting draw by arithmetic correctness. Equally correct or equally wrong answers tie.

At factors 1, 2 and 8 the mean reward rises from 1/2 to 7/8 to 76/47. Accuracy rises from 3/10 to 3/8 then falls to 12/47, below the start. Rewarding only correctness reaches 24/31 at factor 8. These exact policy changes illustrate a failure of the proxy. Real training and human preferences require separate evidence.
