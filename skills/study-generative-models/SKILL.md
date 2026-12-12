---
name: study-generative-models
description: Compare generator distributions, delivered likelihood, sample quality, coverage and conditioning. Use when guidance, decoding, sampling budget or selection could explain a gain.
---

# Check which samples the generator can deliver

Specify the distribution the user needs. Does each request need one plausible answer, several distinct alternatives, or a representative sample at the correct frequencies? Define valid variation within a request, the prevalence of each request type and any rare outcomes whose loss would change the decision.

## Separate the model from the sampler

1. Freeze checkpoints, conditioning inputs, reference data and preprocessing. Record the sampler, step schedule, guidance or temperature, stopping rule, retries and filters. Compare checkpoints under the same sampler and vary the sampler on a fixed checkpoint where compatible. If both must change together, limit attribution to the complete pipeline.
2. Pair requests across systems and repeat draws within each request. Keep raw draws, rejections, duplicates, failures and delivered choices linked. Report quality per request as well as per delivered sample. Compare at equal draw counts and at matched work, counting model evaluations and reranking. Use `challenge-baselines` for tuning opportunities and `measure-performance` for measured costs.
3. Check [quality and coverage separately](https://arxiv.org/abs/1806.00035). Inspect invalid outputs, agreement with the condition, missing modes and frequency errors within each group. Plot coverage against draw count. Compare independent reference subsets of equal size to see how much apparent loss arises from finite sampling. Absence in a small sample leaves the true probability open.

If likelihood and sample fidelity rank generators differently, reconstruct the delivered distribution after all rejection, fallback and selection steps. A latent choice shared across retries can make averaging before retry different from averaging afterward. Check normalization including outcomes with no delivery. Specify the reference law and loss direction. Use `apply-information-theory` for the divergence or coding argument.

## Try to fool the evaluation

Swap conditions, repeat a valid output and corrupt a few outputs. Predict which measures should react. Compare a feature distance with direct task checks or blinded inspection. Vary the representation and inspect close training neighbors against a held-out comparison. Use `audit-data-exposure` for shared sources and `validate-benchmarks` for a questionable judge. Use `validate-probabilistic-inference` when approximating a specified posterior.

Return the quality and coverage tradeoff by budget, variation across independent requests and training runs, and the smallest change that explains the difference. Identify any setting that passes only after filtering or fails a required group.

## Can a perfect histogram hide a broken generator?

Run [the example](scripts/example.py) from this directory with `python3 -IB scripts/example.py`. Two equally likely prompts each request one of two equally likely symbols, A or B for the first and C or D for the second. Each character in a sampler string is an equiprobable ticket drawn with replacement.

Swapping the prompts gives zero total variation distance between the pooled distributions. Every answer violates its prompt. Repeating just one valid symbol per prompt passes every validity check. Both that sampler and the faithful sampler cover half the requested modes in one draw. After four draws per prompt their expected fractions are 1/2 and 15/16. The skewed sampler keeps full support yet reaches only 215/256. These are exact expectations under the toy laws.
