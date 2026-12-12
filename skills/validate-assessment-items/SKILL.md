---
name: validate-assessment-items
description: Review individual training questions, benchmark cases, or scored tasks for answerability and fair grading. Use when authoring, importing, translating, or revising an item, its answer key, or its rubric.
---

# Validate an assessment item

Check the assignment's permissions before opening, sharing or solving an item. If the contributor alone must verify the answer, leave that judgment to them and perform only permitted checks. For a live Summit entry follow `summit-training-data-test-questions`. A mechanical import check alone needs no independent solve.

Identify the capability being assessed, who or what will answer, what evidence they are allowed to see, and what the score is intended to mean. Locate the delivered item and its actual scoring path. Review the rendered prompt or serialized model input, including instructions, option order and exhibits. For a rubric or checklist, identify which criteria are required and how partial credit works.

## Solve before revealing the key

Give an independent reviewer only the material available at answer time, including any permitted reference tools. Record their answer, reasoning, assumptions and any missing information before revealing the key or author's rationale. If everyone available has already seen the key, report that limitation and continue with the remaining checks. Inspect the delivery surface for accidental clues such as an exhibit filename that names the answer, a label in client metadata, or duplicate options expressed in different words.

Compare the recorded answer with the key and argue for the strongest competing answer. For single-best-answer items, identify the supplied fact or applicable rule that defeats that alternative. For multi-label tasks, justify each included and excluded label. For open responses, check that equivalent phrasings or valid methods can receive the credit the rubric promises. A defensible alternative may call for a revised prompt, a broader key, or removing the item from scoring.

## Check the evidence and the grader

- Trace each consequential assertion in the key and explanations to the applicable source or policy version. Distinguish what a source establishes from what the respondent could actually infer. Record unresolved disputes and identify the expertise or missing evidence needed to settle them.
- Exercise the scoring path with a clearly acceptable response, a plausible wrong one, and a boundary case such as an incomplete checklist. If the rubric promises partial credit for two independent steps, submit each step alone and both together. Check their credit against the stated weights and any prerequisite. When presentation order can vary, replay the same semantic answer after a shuffle. In design-only work, record these as proposed controls.
- Bind the review to the prompt, answer IDs and meanings, rubric, explanatory text, exhibit versions or content hashes, and grader revision where relevant. Keep private scoring material off surfaces the respondent can inspect before answering. After edits, recheck the parts whose meaning or delivery changed.

For example, a support-routing benchmark asks for one destination when a customer reports both a duplicate invoice and a failed sign-in. Both queues are defensible under the instructions shown. If the business has a precedence rule, make it available to the respondent and grade against it. If either queue can handle the ticket, score both as valid. A plausible explanation of the author's favorite queue does not resolve the ambiguity.

Return the item ID and revision, independent answer if obtained, competing interpretation, evidence, grader outcomes, and disposition. Use the project's equivalent of accept, revise, or exclude. For a batch, give reviewed and unresolved counts against the eligible total and identify any sampled quality checks. Passing an editorial review alone cannot establish validity or reliability for an entire assessment.
