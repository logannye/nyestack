---
name: challenge-baselines
description: Determine whether a scientific comparison gives competing methods a fair chance. Reconstruct strong baselines, match information and tuning opportunities, and isolate what actually caused an apparent advantage.
---

# Give the strongest rival a chance to win

Write the exact comparison. Best quality at a fixed budget, cost to reach a target, performance of the whole system and the contribution of one component can have different winners. Identify the claim that matters before choosing what to equalize.

## Establish a credible comparison

1. Select the strongest relevant published or deployed approach, a simpler alternative and a controlled removal or replacement of the proposed mechanism where informative. Explain exclusions. Check the rival's documented configuration on a known case, including preprocessing, stopping and failure behavior. Resolve a substantial reproduction gap or limit the comparison to the implementation actually tested.
2. Inventory each side's available inputs, supervision, pretraining, retrieval, tools, numerical precision, tuning effort, test-time search and scoring rules. Declare which differences belong to the intervention. For a component claim, hold the surrounding system fixed or cross it with the component. Verify the ablation still works.
3. Tune each method within a justified development budget using appropriate ranges and the same selection criterion. Report failed trials, inherited tuning and unavailable cost information. A shared learning rate may handicap one method. Equal trial counts can conceal unequal spend.
4. Freeze the entrants before fresh evaluation. Pair cases and reset relevant state. When resource constraints cannot all match, report comparable operating points and mark unsupported regions. Use `measure-performance` for measured costs or speed and `analyze-research-evidence` for uncertainty.

## Example of an apparent search breakthrough

A proposed ranking rule solves 42 of 50 synthetic puzzles with eight candidate expansions per puzzle. The incumbent solves 30 with one. Give both the same verifier, stopping rule and eight-expansion allowance. The incumbent now solves 43. At one expansion the proposal solves 31.

The original twelve-puzzle advantage disappears at the matched limits. Keep both budgets in the report. Neither one-puzzle difference settles superiority on new puzzles. For a claim about cost, measure actual expansions and the cost per expansion.

Return the comparison table, the strongest surviving alternative, the gaps that could change the conclusion and the smallest additional control worth running. A fair tie or a simpler winner is a useful finding.
