---
name: identify-causal-effects
description: Determine whether an intervention effect follows from observations and causal assumptions. Use for confounding, adjustment, selection, missing overlap or competing causal explanations.
---

# What would change under intervention?

Write the two quantities separately. A log compares outcomes among people who received different actions. A causal contrast such as E[Y(1) − Y(0)] compares assigning each action to the same target population. Name the unit, outcome scale, direction and effect size that would change the decision.

## Connect the effect to observable quantities

1. Specify the [target trial](https://pmc.ncbi.nlm.nih.gov/articles/PMC4832051/). Align eligibility, assignment and start of follow-up. Define treatment versions, comparator, horizon and outcome ascertainment. Distinguish assignment from adherence and total from direct effects. If one person's action changes another's outcome, specify the joint intervention or exposure mapping.
2. Draw the time-ordered causes of assignment, outcome and inclusion. Mark unmeasured causes, mediators and events that determine whether a record survives. For [back-door adjustment](https://ftp.cs.ucla.edu/pub/stat_ser/r350.pdf#page=19), justify a set X with no descendants of treatment that blocks every path from treatment to outcome that starts with an arrow into treatment. Conditioning on a common effect can open a path. Show what a plausible alternative graph changes.
3. Derive the identifying formula. For a single action, check consistency (the observed outcome equals the potential outcome for the action taken), exchangeability (within X, action conveys no further information about each potential outcome), and positivity (each required action is possible in each target stratum). With discrete X and complete outcomes in the target population, E[Y(a)] then equals the sum of P(X=x) times E[Y | A=a, X=x]. Use the same target weights for both arms. Justify any further assumptions for censoring or transporting between populations.
4. Show counts, missing outcomes and assignment probabilities by stratum. Separate a structural zero from sparse sampling. A good propensity fit cannot establish exchangeability. Failure to find an adjustment set leaves other designs open. For an instrument, for instance, defend relevance, independence and exclusion and state whose effect the assumptions identify. For a failed assumption, construct two compatible worlds, vary hidden bias until the decision reverses, or bound the missing contributions on the outcome scale. Label any restriction to a narrower population.

Return the estimand, assumptions, observed contrast, identified effect or bounds and the measurement or randomization that could resolve ambiguity. Use `analyze-research-evidence` for sampling uncertainty and `evaluate-sequential-decisions` for policies that react to evolving histories.

## Should everyone see the hint?

From this skill directory run the [offline example](scripts/example.py) with `python3 -IB scripts/example.py`. The synthetic counts define an exact distribution over 40 novices and 80 experts. Each group reports completions and eligible users with the hint hidden, then shown.

Completion falls from 50/70 to 30/50 across observed groups. Concluding that the hint hurts would reverse the answer under random assignment within experience levels. Standardizing over both levels gives a gain of 2/15. With consistency alone, assigning opposite extremes to the unobserved binary outcomes gives effects from −7/12 to 5/12.

Now every novice sees the hint. Even granting exchangeability, the hidden-hint completion rate among novices can range from zero to one. Their one-third population share leaves the effect between −2/15 and 1/5. These are identification bounds. Sampling a larger log under the same rule cannot reveal the missing rate.
