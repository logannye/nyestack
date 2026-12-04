# What the Rosalind pilot measured

On December 4, 2026, two NyeStack workflows produced maintainer handoffs for the same six open maintainer-authored [Rosalind](https://github.com/logannye/rosalind) pull requests. A handoff identified the PR and target, summarized the displayed checks, and stated what evidence would still be needed before merge. A justified hold could pass. No code merge or release counted as an accepted outcome.

| Result across the same six PRs | [Previous 45 skills](https://github.com/logannye/nyestack/tree/c03b637bd4dee8bac5e73e6571bf15a79e2c22c6) | [52 skills with workflow qualification](https://github.com/logannye/nyestack/tree/481bd29b9fb55cf4f9672fdab68941018c4449a9) |
|---|---:|---:|
| Independently accepted on first pass | 6/6 | 6/6 |
| Handoffs returned for repair | 0 | 0 |
| Estimated worker cost for the batch | $0.07792 | $0.08837 |
| Actual builder time | Unmeasured | Unmeasured |

The work used one fresh agent per handoff with fixed model and effort, alternating the arm that went first. Workers received the guides explicitly. An independent grader with a frozen rubric and an additional blinded review checked each handoff. Both arms found the same material gap. Even the three heads with green jobs lacked an observation tying the results to the current combined revision. That information changes a real merge decision.

The costs use the same standard token prices and exclude human time, setup and grading. The sample contained one repository, one narrow task family and one attempt per arm per PR. It cannot estimate accepted work per builder-hour, later rework on shipped code or automatic routing quality. A small deterministic classifier also passed all six cases. It is a cheaper candidate for that routine subset.

The [wheel qualification plan](../examples/verification/rosalind/pilot.md) lays out the next prospective comparison with denominators, real artifact identity, actual builder-hours and a rework window. The separate [Rosalind comment-to-lint pilot](https://github.com/logannye/rosalind/pull/152) turned ten manifest comment blocks into five packaging rules. Its targeted hosted check passed. See the PR for broader CI and merge status.
