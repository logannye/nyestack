---
name: test-emergent-mechanisms
description: Test which local interactions can explain a collective pattern. Compare matched removal and restoration with a common cause or another microscopic rule, then find an intervention that distinguishes the explanations.
---

# Which interaction explains the pattern?

Two lights flash together. One may follow the other, or both may follow a clock. Even a perfect recording of their ordinary flashes could fit both explanations. Delay the first light while leaving the clock alone. Does the second light follow the delay?

1. **Define the pattern before fitting the rules.** Choose the unit, population, scale, observation window, statistic and decision threshold. Include a baseline that preserves individual activity. Two lights that are almost always off will agree often by chance. For a pattern that unfolds over time, distinguish [first appearance from persistence](../analyze-collective-dynamics/SKILL.md).
2. **Build at least two explanations.** Specify who can observe whom, when each participant updates and which inputs they share. Include a rival such as a common signal, a constraint on total resources or a sampling rule. Reproduce the measured pattern from each set of [local rules](../model-agent-interactions/SKILL.md). Compare their predictions for the full observable distribution. Equal averages may hide a useful difference.
3. **Remove the proposed interaction and put it back.** Keep the same initial states, shared inputs, timing and observation process. Replace the lost input with a control that preserves individual activity. Check those rates after removal and check recovery after restoration. Report any remaining differences. Loss of the pattern supports necessity within this comparison. Persistence can reflect a redundant path. Recovery can occur through a different path.
4. **Freeze a test on which the rivals disagree.** Choose a feasible perturbation and record each prediction, its uncertainty and the smallest difference the measurement can resolve. Check that the perturbation reaches its intended target and leaves the rival channel alone. Replay all conditions with a second implementation or an independent calculation. If both explanations still fit, report what observation would separate them or why the available interventions cannot.
5. **State the scope of each result.** Give the conditions under which the rule generates the pattern, the matched intervention under which the pattern disappears and the explanations still compatible with independent observations. For actual intervention effects use [causal identification](../identify-causal-effects/SKILL.md). For a circuit inside a learned model use [model mechanisms](../test-model-mechanisms/SKILL.md).

## Does one participant copy the other?

With `engineering-mode` installed alongside this skill, run from this directory

```sh
python3 -IB ../engineering-mode/scripts/science.py test-emergent-mechanisms examples/problem.json examples/evidence.json
```

In the [example](examples/problem.json), agreement falls from 13/16 to 5/8 when copying stops and returns to 13/16 when copying resumes. Both participants remain active 3/4 of the time. A common signal produces the identical joint distribution without copying. Flipping the first action while preserving the signal predicts agreement of 11/16 under copying and 3/16 under common drive.

Change the threshold to `"5/8"` in a copy. Now the cut still reaches the threshold and the original necessity claim fails. The flip still separates the two explanations. See the [exact comparison](references/method.md), [replay input](examples/evidence.json) and [linked study](../engineering-mode/references/organization.md).
