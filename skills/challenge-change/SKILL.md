---
name: challenge-change
description: Independently review a consequential change by testing distinct failure hypotheses, replaying findings, and separating confirmed defects from material unresolved concerns.
---

# Challenge a change

Pin the revision and intended behavior. Read the affected caller contract and the diff. Choose failure hypotheses with different causes, such as stale compatibility data, an incorrect boundary result, or a missing durable side effect. Scale the number of reviewers to the cost of being wrong. A single reviewer can run these checks when the task is small.

## Review and replay

1. Give independent reviewers a fixed base, target, hypothesis, and isolated workspace. Ask for the smallest observation that could disprove the change's promise. Keep their scratch inputs separate from the implementation under review.
2. Collect the command or fixture, required settings, expected outcome, observed outcome, and the affected caller. For a claimed regression, compare the base under the same conditions where feasible. A preexisting defect has a different attribution.
3. Have the review owner replay each candidate finding against the target. Combine reports that arise from the same cause. Preserve materially different consequences when one fix affects several callers.
4. Keep a short list of important questions that could not be resolved. For each, identify the missing prerequisite, plausible effect, and cheapest decisive check. An untested concern remains open. A failed reproduction needs its conditions recorded before it can clear a risk.

Test an interaction between changes that passed separately when they share an assumption. One reproduced violation of a required guarantee blocks acceptance regardless of the votes. Keep the reproducer until the repair passes on the combined revision. If a reviewer drops out, reassign the hypothesis or list it as untested.

A field rename might break a released client in a reproducible fixture. A different customer extension might depend on that field but be unavailable. Report the first defect with replay evidence and the second dependency as an open compatibility question.

Return confirmed findings in consequence order, scope checked, and open questions that could change the decision.

Use `test-contract` to replay each disputed behavior on the original, a deliberately defective fixture and a legal alternative. Record the first violated assertion independently. Failure to compile or a timeout cannot stand in for detecting the intended behavioral defect.
