---
name: summit-training-data-test-questions
description: Create original, expert-level biology and medicine training tasks and evaluation questions for AI labs. Write and verify full solutions, answer keys and rubrics, build v1 ZIPs, or review an explicit AfterQuery Summit assignment.
---

# Biology and medicine training tasks

## Choose the destination first

**Independent lab work is the default.** Author complete, original tasks for direct sale, internal use, model training or evaluation. You may generate, revise, solve and verify the entire item, including the graded fields. Use model-assisted drafting, blind solves and computational cross-checks as useful. When asked for a task, deliver the finished ZIP. Carry a selected research angle through to an actual question, key, worked solution and rubric. When the user asks only for ideas, explanation, editing or review, match that scope.

The legacy skill name, a request for “Summit format”, a prior example and the `summit-task-package-v1` schema specify no recipient. They do not activate portal rules. Continue the chosen destination through follow-ups. An explicit change to independent creation starts a new work product. Never relabel a restricted submission for resale.

- **Direct lab or own collection.** Follow the user's brief and any actual buyer specification. With no specification, use the five sections and v1 archive below. Treat these as house conventions. No portal, account, contributor-only authorship, mandatory manual rewrite, fixed model thresholds, submission quotas or private Summit history are prerequisites.
- **Named external assignment.** Apply only that assignment's relevant terms. For an actual AfterQuery Summit entry, use the [Summit-only workflow](references/summit-rules.md#afterquery-summit-only) before working with its contents. Keep those limits through revisions of that entry. If the destination of existing restricted material is genuinely unclear, clarify its use while continuing fresh independent work.

## Design for expert reasoning

1. Default to **Biology/Medicine**, **Reasoning**, **Text-only** and an exact short answer. Honor a different brief. Use esoteric subject matter when it improves the inference. Supply every relevant fact, including any nonstandard convention. Identify one step that would challenge an experienced researcher even with perfect recall.
2. Compare two or three mechanisms privately using the [author workbench](references/author-workbench.md#compare-candidates-before-drafting), unless the user has already chosen one. Start with the strongest rival interpretation. Change one observation so it becomes defensible, then establish which experimentally meaningful observation separates it from the intended conclusion. Keep the original scientific preparation, quantities and readouts consistent.
3. Remove the field-specific names. If sorting, generic algebra, exhaustive cases, a single memorized fact or one explicit rule still settles the item, change the inference. A difficult neuroscience task might depend on whether a control isolates release, diffusion or receptor activation. Distinguish necessary, sufficient and merely compatible mechanisms.
4. Use synthetic, nonidentifying cases. Verify consequential background facts in primary sources. Keep hypothetical data separate from published measurements. Start fresh when a similar question, answer, dataset or exhibit is proprietary, previously submitted or of uncertain provenance. Never include confidential prompts, private reviewer feedback or personal data in a lab package.
5. Keep the solution [feasible by hand](references/author-workbench.md#check-the-hand-solution-and-the-strongest-rival), including intermediate values, symbolic work and precision. If the brief requests an image, use it only for indispensable evidence. Apply the [legibility and necessity checks](references/author-workbench.md#separate-reading-from-reasoning). A misread label or a tracing error contributes no evidence of reasoning difficulty.

## Write the question as an exam stem

Lead with the patient, specimen, preparation or observation. State what was measured and when. Distinguish observations, assumptions and predictions. Use precise, impersonal exam prose. Give the deciding fact to the learner. End with one closed-ended question that specifies the response, units, order and precision as needed. Keep intermediate steps and the rationale out of the stem.

Use the user's writing samples, drafts and corrections to match cadence, terminology and emphasis across all fields. Preserve harmless individual phrasing. Never invent personal experience, attribute generated prose to a person or claim an unverified voice match. For copyedits maintain chronology, qualifiers and grading semantics. For notation-only work preserve meaning and prose exactly. Follow the [LaTeX conventions](references/latex.md).

## Create and review the complete item

Use the [field contract and source test](references/summit-rules.md#complete-the-five-sections). Return all five sections in a readable companion or in chat when requested. Keep the canonical machine-readable item in the ZIP.

1. **Classification.** Select field, raw subject, modality and Reasoning. Identify the decisive specialist inference privately.
2. **Question and answer key.** Supply the self-contained stem, answer format, one bare canonical answer and genuinely equivalent accepted forms. Set the grading type and applicable precision. Keep adjudication labels outside the prompt.
3. **Solution.** Derive the answer in numbered steps from the learner's evidence. State exactly why the strongest alternative fails. Do not invent an unstated assumption to save the key.
4. **Grading rubric.** Write 3–5 independent, observable criteria totaling 10 points. Give exactly one final-answer criterion the unique highest weight and include the actual key. Check full, partial, wrong and equivalent responses. Include likely errors where helpful.
5. **Sources.** Choose **Original** or **Published source** from what establishes the key. Include precise citations in `references` for material used. State the origin decision and reason privately even when the v1 file lacks a selection field. Track rights to reuse text, data and attachments separately.

Perform the [private review](references/review.md#decide-on-the-exact-version) on the exact version. Independently rederive the answer from the learner view, challenge the strongest alternative and repair ambiguous evidence. Use a [blinded first attempt](references/author-workbench.md#blinded-first-attempts) when possible. For multiple choice, shuffle the displayed options and retain the mapping privately. Never show a blind solver the answer-first storage order, key, references, solution, rubric or prior attempts. Separate correctness checks from measured difficulty. Report any missing check honestly. A practice score cannot certify frontier difficulty.

## Build and check the ZIP

Prepare one clean directory per item using the [v1 layout](references/summit-rules.md#build-an-independent-package). With paths relative to this skill, run

```sh
python3 -IB scripts/preflight.py /path/to/task.json --build /path/to/item-v1.zip
python3 -IB scripts/preflight.py /path/to/item-v1.zip
```

The builder reads only the JSON and explicitly declared sibling assets. Use a new filename for each revision. Without `--build` the check is read-only. Read the delivered archive back, compare every member with its reviewed source, and inspect formatting, citations, binary metadata and any exhibit. Correct failures, rebuild and recheck. Keep the editable source available. For a batch provide separate ZIPs with stable IDs and versions unless the buyer supplies another contract.

Keep a private record of version, digest, provenance, actual assistance, review scope, answer origin, source rights, prior distribution and any unresolved buyer terms. Keep optional credits, internal findings and scores outside deliverables. Preserve required disclosures, licenses, citations and contributor credits in the required location. Never attest to sole authorship, exclusivity or buyer acceptance. Discuss unresolved permissions privately before external delivery. Creating a package grants no authority to send, upload or sell it.

Hand back the ZIP, classification, source choice, grading type, checks performed and any open issues. For a pack of items keep labeled training data separate from held-out evaluation material. A ZIP containing the answer key is for the dataset owner. A model taking the test receives only the learner view.
