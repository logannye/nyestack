---
name: plan-proof-reductions
description: Break a conjecture into alternative proof strategies, shared lemmas and independently checkable implications. Determine which obligations can proceed together.
---

# Plan sufficient proof reductions

Write the target before the strategy. Name the exact definitions and allowed assumptions. Try a direct argument, an obstruction and a reduction to a known special case. Rank branches by what success or failure would teach, what can be checked and which other branches reuse the work.

The [reset-word walkthrough](../engineering-mode/references/computer-science.md#work-a-proof-plan-alone-or-across-workers) demonstrates a refuted intermediate lemma, a surviving conditional route and an unresolved construction.

1. List sufficient sets of premises. In “A and B, or C” both A and B belong to one branch. Show how their conclusions imply the target, with any conversions and exceptional cases. Write a conditional proof first when feasible. Record a speculative implication as its own open obligation.
2. Share one node only when the statement, context and allowed assumptions agree. Separate existential witnesses may differ. Check parameter dependence and direction of implication. A repeated goal on a path needs a well-founded induction argument, including the smaller case, measure and base. Encapsulate that argument in one lemma.
3. Try to break each branch by removing a premise or changing the order of quantifiers. A counterexample to an auxiliary lemma closes that branch. Save the original target and other branches. Use [lemma synthesis](../synthesize-auxiliary-lemmas/SKILL.md) at the first blocked inference.
4. Pick one affordable leaf or distribute distinct leaves. Budget the join and independent review before expanding. On return, check the result at the exact assigned type. Use [formal integration](../integrate-formal-theories/SKILL.md) for the final application and inspect the dependencies actually used.

## Try a shared lower bound

From this directory run `python3 -IB scripts/plan.py examples/ramsey.json`. The [example](examples/ramsey.json) has one lower bound and two possible upper arguments. Either upper argument still requires the lower bound and a separate proof assembling the threshold. A single agent can choose the five-cycle witness and the fan argument. Parallel workers can also try the enumeration.

Use the [snapshot format](references/plan.md) to resume or split a large investigation. The tool issues work and identifies candidates for review. It never verifies a mathematical implication or grants authority. Return the chosen reduction, conditional argument, remaining leaves, negative evidence and consumer obligations.

See the [mathematics guide](../engineering-mode/references/mathematics.md) for related decisions and the shared handoff.
