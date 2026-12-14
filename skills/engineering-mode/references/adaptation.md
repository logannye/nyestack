# What happens when the team sees its score?

Two program selectors can each validate (0) or chase a benchmark (1). The evaluator switches rubrics after seeing their joint response. Does publishing the rubric preserve independent performance when neither participant can benefit from changing alone?

## Run the comparison

From the repository root or a matching installed skills directory's parent, run

```sh
python3 -IB skills/engineering-mode/scripts/science.py adaptation \
  skills/engineering-mode/examples/adaptation.json skills/engineering-mode/examples/outcomes.json
```

The [plan](../examples/adaptation.json) fixes the public model and predictions. Freeze the [independent outcomes](../examples/outcomes.json) separately. For a confirmation run, use the two trusted file digests with [the science runner](science.md). Record the response table before opening outcomes. Only the evaluation step needs the second file. The included data are a constructed example with no real participants.

| Check | What the example establishes |
|---|---|
| [Disclosure](../../study-observer-effects/SKILL.md) | Hidden responses stay at 00. The hidden rule settles at 1. With disclosure the rules alternate 0, 1 and the responses alternate 00, 11. |
| [Adaptation](../../study-adaptive-systems/SKILL.md) | Freezing the first rubric eliminates switching. The joint state remembers the previous response, so its cycle can begin one tick later than the rule cycle. |
| [Strategy](../../analyze-strategic-interactions/SKILL.md) | Neither participant has a profitable deviation at either disclosed response. At rule 1, response 11 earns independent total 2 when 00 could attain 10. |
| [Ancestry](../../study-evolutionary-dynamics/SKILL.md) | On the first transition the independent mean falls from 5 to 1. Both new programs descend from the second initial program, whose score was 4. Representation accounts for −1 and changes within that lineage for −3. |

The displayed score rises from 2 to 8 on that transition. The reversal disappears on the next transition. This example establishes a reachable loss and a cycle. It gives no estimate of the causal effect of publishing a real dashboard or the probability of adopting these responses.

## Test a decision

Add a top-level `"contract": {"max_drop": 0}` to a copy of the plan. Every individual claim verifies, yet the contract fails at tick 1. It requires **every reachable disclosed response**, including the transient, to be an equilibrium under that tick's payoffs and to lose at most the specified nonnegative amount in independent mean relative to the constant hidden response. A tolerance of 4 passes here. That sensitivity check does not change the original decision. A failed required claim still blocks the combined result. Missing parentage keeps acceptance open.

Keep the original files and the JSON report together. The [study record](../examples/adaptation-study.json) expects `report.json` alongside both inputs. Follow [research history](../../audit-paper-claims/references/history.md) to track revisions. A change to the outcomes can reopen the conclusion even when the response paths are identical. Check [exposure](../../audit-data-exposure/SKILL.md) before relying on independence.

## Construct another study

Use exactly the example fields. Version 1 takes kind `evaluation`, two participants, two actions each and one to eight rules. All IDs start at zero. Response indices 0, 1, 2, 3 denote profiles 00, 01, 10, 11. The [observer table](../../study-observer-effects/references/method.md) determines the two paths. Add `payoffs[rule][profile][participant]` with exact rational entries. Responses are inputs. Checking deviations does not predict which equilibrium will be selected.

The [joint update](../scripts/adaptation.py) starts at the hidden response and initial rule, with singleton memory and topology. At each tick replace the previous response with the current one and advance the rule using that response. Replay the resulting full transition table separately for each regime. Check every projected edge through the repeat, including the closing edge. Both paths depend only on public inputs.

The audit gives four pairs of integer scores from −1,000,000 to 1,000,000 in profile order. Use their sum as social welfare and their mean for the disclosure comparison. For the first two disclosed populations give one parent index per second-round program in `parents`. Use null for an unknown parent. Participant positions label programs at a census. They do not identify lineages across censuses. The audit is a complete table for this synthetic system. Incomplete field observations need a separate identification argument.

Claim both periods and the existence or absence of a strict reversal as in the observer guide. Give `equilibrium` and `optimal` booleans for each rule, including unreachable ones. Claim both signed Price terms for the first transition. Inspect each source digest and subreport. A [Lean identity](../../study-evolutionary-dynamics/references/Attribution.lean) covers the arithmetic after scaling to common integer units and clearing the positive population denominators. The parser, table construction, observed parent links and independence of the audit remain separate obligations. Use the individual checkers for other population sizes or game dimensions. Use `bundle` for unrelated claims without the shared transformations.
