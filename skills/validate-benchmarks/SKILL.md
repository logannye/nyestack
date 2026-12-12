---
name: validate-benchmarks
description: Decide which capability claims and model rankings a benchmark score supports. Use when task coverage, shortcuts, grading errors or reasonable changes to the test could alter its interpretation.
---

# Test what the score measures

Name the intended capability, the population, the decision the score informs and a plausible way to score well without that capability. For a claim about which part of an agent caused a gain, use `evaluate-reasoning-agents`.

## Challenge the test

1. Map sampled cases to the demands of the intended use. Count distinct sources, templates and task families. Inspect missing groups, duplicates, ambiguous labels and floor or ceiling effects where decisions matter. Trace possible training or tuning exposure with `audit-data-exposure`.
2. Try a shortcut such as answering visual questions from text alone. Build matched pairs where changing the image changes the answer while the question stays fixed. Also vary irrelevant formatting while preserving the answer. Verify the pairs independently. A strong shortcut weakens the interpretation of a high score. Its failure leaves other shortcuts open.
3. Calibrate the rubric on development examples. Freeze the judge version, prompt and scoring rule. On fresh outputs, compare with independent outcomes or blinded adjudication. Include valid alternatives and persuasive errors. Swap answer order, mask model identity and test length or style preferences with equally correct answers. Report rater agreement before adjudication and count false accepts, false rejects and unresolved cases by system and relevant group. Check whether raters share a systematic error.
4. Rescore the same outputs under defensible graders and compare paired results across equivalent task formulations. Keep the planned analysis primary. Show which rankings survive plausible grading errors and which change when the target population is reweighted. Separate exact differences on this finite set from uncertainty about new families. Use `analyze-research-evidence` for inference at the independent sampling unit.

Return the supported uses, disputed rankings and smallest repair or fresh check needed. Document the dataset version, provenance, sampling, labels, exclusions, scoring procedure and permitted uses. Recheck a revised benchmark on independent material.

## Example of agreement hiding a reversal

On 20 questions a judge accepts 18 answers from A and 16 from B. An independent checker finds four false accepts for A and one false rejection for B, with all other decisions correct. Agreement is 35 of 40 decisions, yet B leads 17 to 14 on the checked answers. Withhold the judge-based ranking. Inspect the four errors for a shared cue and test any correction on fresh answers.

For fixed sets of agent outputs with exact labels, the [paired replay](../evaluate-reasoning-agents/references/replay.md) separates false accepts and rejects from selection errors. It requires `evaluate-reasoning-agents` alongside this guide.
