---
name: study-data-value
description: Estimate the marginal value of training data, labels, filtering, synthetic examples or mixture changes. Compare additions and replacements under matched acquisition and training budgets.
---

# Decide which training data are worth using

Name the choice, the next best use of the budget and the deployment population. Specify the starting corpus, learner, target metric and minimum useful difference. Adding a source asks what another investment buys. Replacing an equal allocation asks which source earns that allocation. Estimate both when the proposed benefit could come from doing more training.

## Make the comparison credible

1. Trace candidate records to sources, versions, permissions, duplicate groups, annotators and any generating teachers. Freeze the eligible pool before selection. Check what the learner actually consumed after filtering, packing, truncation and resampling. Count distinct sources alongside effective exposures. Use `audit-data-exposure` for related evaluation items, fitted selectors and feedback.
2. Compare the unchanged corpus, random selection from the same eligible pool, a strong simple rule and the proposed selector. Match any labels or privileged information available at selection time. Include repeated training on existing data when extra updates are a plausible explanation. Check removal and replacement of a source by retraining. Treat an influence score as a prediction to test.
3. Use a [fixed training procedure](https://arxiv.org/abs/2304.14108) to isolate the data change. Pair initial states, schedules and training budgets. Track examples, effective tokens, updates, labeling, generation, scoring and rejected candidates. At equal tokens a smaller corpus may repeat more often. Vary repetition separately. For a purchasing decision, also compare the best achievable outcomes at equal total cost. Use `challenge-baselines` for tuning and `measure-performance` for measured resources.
4. Freeze selection before fresh evaluation. Repeat the acquisition and training process at the independent source and run levels. Compare paired outcomes across target groups, including regressions and failed runs. Test several mixture fractions or starting corpora if complementarity or diminishing returns could change the choice. Use `analyze-research-evidence` for uncertainty and `test-scaling-laws` for extrapolation.

Report incremental gain against each alternative, resources matched and unmatched, and the budgets and populations where the choice changes. Keep evidence for a source conditional on its companions and learner.

## Did the selector earn its extra label?

Run [the example](scripts/example.py) from this directory with `python3 -IB scripts/example.py`. A nearest-neighbor classifier starts with labeled points 0 and 28. Ties favor the smaller point. Buy one label from 18, 22 and 26. The proposal picks the median, 22. A rival takes the point farthest from its nearest labeled neighbor, 18. Test all fourteen odd points between the seeds.

With positive labels at 10 and above, the median improves from 12 to 13 correct. Every single addition is enumerated. Uniform choice averages 13 and the rival gets 14. The apparent selection gain disappears. Move the cutoff to 12 and the training labels stay identical. The median now gets 14, beating the rival by one and the uniform average by 2/3. The two finite tasks show why the target matters even at identical label budgets.
