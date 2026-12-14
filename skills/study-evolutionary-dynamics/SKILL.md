---
name: study-evolutionary-dynamics
description: Explain trait changes in evolving programs, search strategies or populations. Trace ancestry, separate replacement from change within lineages using the Price equation, and test selection against neutral drift.
---

# Did the members change or get replaced?

A population of programs can get faster even when every copy runs exactly like its parent. Start with two complete censuses and a trait measured in the same units on the same tasks.

1. **Fix the population.** Specify the unit, eligibility, weights, census times, evaluation environment and update order. Distinguish a score used for selection from the trait under study. Reevaluate archived programs against a fixed panel to isolate a change in the yardstick. For a score that affects the next census, check [observer effects](../study-observer-effects/SKILL.md).
2. **Recover the links.** Give each original member an ID, including those leaving no descendants. Link every copy and survivor to its source using the event log. Equal scores or identical code can hide distinct ancestry. [Reconcile the records](../reconcile-data/SKILL.md) before attributing change. Flag unknown parents, new arrivals and recombination. For multiple sources, justify ancestry weights and test other defensible allocations.
3. **Account for the shift.** First replay replacement with parent traits unchanged. Then compare each descendant with its own source. Reconcile both terms to the observed mean change. Inspect counts and individual differences even when the terms cancel. Repeat at each census and verify that consecutive totals telescope over the same endpoints.
4. **Challenge the explanation.** Compare the realized shift with a specified neutral copying process that respects the same eligibility and capacity constraints. Repeat across independent populations. Hold contributions equal to isolate transmission, and freeze edits or [learning](../study-adaptive-systems/SKILL.md) separately to distinguish mutation from adaptation. For coevolution, cross archived strategies with both old and new opponents to detect gains specific to the matchup.

Return the ancestry table, both terms, extinction and change counts, neutral contrast and remaining ambiguities. Report which claims survive alternative assignments. A causal claim about selection needs [identification](../identify-causal-effects/SKILL.md). For long-run fixation or extinction probabilities specify and [analyze a stochastic process](../analyze-stochastic-dynamics/SKILL.md).

## Can the same endpoints tell two stories?

With a matching sibling engineering-mode installation, run from this directory

```sh
python3 -IB ../engineering-mode/scripts/science.py study-evolutionary-dynamics examples/problem.json examples/evidence.json
```

In the [example](examples/problem.json), the mean falls from 5 to 1. Both descendants come from member 1, whose trait was 4. Replacement accounts for −1 and changes within the lineage for −3. Change `parents` to `[0,1]` in a copy. The mean still falls by 4, now entirely within lineages. See the [method and neutral control](references/method.md) and the [joint study](../engineering-mode/references/adaptation.md).
