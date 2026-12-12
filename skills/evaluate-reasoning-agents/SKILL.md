---
name: evaluate-reasoning-agents
description: Evaluate claims that a model learned to reason or plan when retrieval, tools, memory, search, retries or verification could explain a gain. Use for attribution, repeated attempts and transfer across tasks.
---

# Isolate the model’s contribution

State whether the claim concerns a complete agent, a model under fixed conditions or a particular reasoning strategy. For a decision about reducing human supervision, use `qualify-agent-workflows`.

## Separate the explanations

1. Cross old and new models with old and new scaffolds on the same tasks. Check that each combination works. Compare direct answers, then isolate likely causes such as retrieval, tool access, memory or search. Give both models the same evidence to separate finding information from using it. A gain confined to one scaffold suggests an interaction.
2. Freeze the information available at each step, call and token limits, attempt count, stopping rule and selector. Match budgets for attribution and show ordinary operating points for a product claim. Record actual usage, failed calls, timeouts and abandoned attempts. Reset state for independent trials. Treat retries that inherit feedback as one adaptive procedure.
3. Check factual claims against the sources and tool results available at decision time. Verify final state and unintended action effects independently in an authorized test environment. Keep hidden checks outside the agent and selector. Test whether a convincing wrong trajectory fools the verifier. Use `validate-benchmarks` if the grader could determine the winner.
4. For k independent attempts per task, report first-attempt success, the fraction of tasks with any success (pass@k), the fraction with all k successes (pass^k) and success of the answer the actual selector returns. Specify the sampling scheme, missing outcomes and denominator for each. Keep per-attempt accuracy and success after adaptive retries separate.

Repeat the contrast under meaning-preserving changes and on reserved task families or environments. Show paired effects by family separately from variation across reruns. Return the narrowest supported claim and the next discriminating test. For a planning claim, vary required lookahead while holding surface cues and available evidence fixed.

## Example of a selection gap

Two independent attempts on each of ten puzzles solve three puzzles both times, two only on the first try, three only on the second and two neither time. First tries solve 5/10, pass@2 is 8/10, pass^2 is 3/10 and 11/20 attempts succeed. A verifier choosing six correct answers delivers 6/10. Two puzzles with a correct candidate still end in failure.

For a fixed set of exact-answer tasks, use the [offline replay](references/replay.md) to separate candidate coverage, selection and grading errors in a crossed experiment.
