# Summit rules and review

The current assignment and portal checklist govern. The team updates supplied December 19, 2026 supersede the earlier instructions on these points.

- **Reasoning only.** Knowledge questions are no longer eligible. Provide or make derivable every necessary research result, correlation, convention, table value and identifier. A citation alone cannot supply a premise. If all facts together reveal the key immediately, redesign the inference.
- **Previously approved tasks.** Where eligible, update the work to current standards and submit as a net-new task. Keep the earlier approval intact. A duplicate flag ends that resubmission. Do not try wording changes to evade it. Regular returned tasks still follow their actual return instructions.
- Classify the source of the answer separately. Check the live definitions of Original and Published Source. An answer derived from the givens can be Original even when papers support the setup. If the answer rests on published material, identify Published Source and pinpoint the evidence. Supply every necessary premise in the question under either label. Cite supporting work in either case. Use the [private review](review.md) to distinguish the origin of the deduction from the origin of the biological facts.

The remaining limits, assistance rules and evaluation details below are a December 6, 2026 snapshot with subsequent editorial feedback. Verify them against the live assignment before relying on them.

## Exam prose on every submission

The December 13, 2026 reviewer feedback applies to the question stem. Follow the [exam stem review](../SKILL.md#write-the-question-as-an-exam-stem) for new items, returns and imported content. Check formal, impersonal grammar, givens before the single ask, consistent field notation and units on dimensional quantities. Remove backstory and instructions about the solution method.

NyeStack's editorial default is a hypothetical vignette. The local preflight flags common first-person phrasing and simulation wording in stem prose. Read the full vignette in context, including any quoted text, math and code that the prose check skips. Preserve the distinction between assumed conditions, model predictions and empirical findings.

## Editorial assistance in NyeStack

NyeStack supports AI-assisted prose refinement of existing drafts. Use the [draft-editing workflow](../SKILL.md#refine-an-existing-draft) for a direct copyedit or for feedback within a paid assignment's editorial scope. The supplied instructions below name two uses of AI, topic brainstorming and transcription of existing equations. They do not document an exception for AI-written replacement prose in paid fields. If Summit issues different instructions for an assignment, apply them to that assignment and record their source with the applicable scope.

## What the contributor supplies

- Use the assigned Biology/Medicine field: clinical diagnostics, molecular and cell biology/genomics, neuroscience, ecology/plant biology, or the domain's other field. Enter the specific raw subject and select Reasoning. Confirm the label in the portal even after import. Do not invent a ZIP field for it.
- Write an original, self-contained, stable graduate-level question with one unambiguous target and an explicit answer format. Use peer-reviewed sources for nonobvious facts. Separate the measured or hypothetical data from background facts. Check that a brief search, an undergraduate shortcut, or brute force cannot recover the answer.
- Count the actual field including markup. Maximum lengths are 3,000 characters for the question, 30,000 for the solution, and 5,000 for each answer. The portal's counter settles boundary cases.
- Supply one bare canonical answer. Record equivalent representations separately and state required precision in the stem. For a multiple-choice import, provide 5–12 options with the single correct option first. For exact match, use one entry in `finalAnswer` and any equivalents in `acceptableAnswerVariants`.
- Write a numbered derivation with every variable introduced, calculations and units visible, and every consequential premise available in the stem. Use SI or a stated field convention. Keep any assessment commentary outside the solution.
- Write 3–5 distinct yes/no grading criteria totaling 10 points. Mark exactly one final-answer criterion, state the actual key in it, and give it the most points (usually 5). Name any common wrong answers separately and check each against all accepted forms. Full correctness follows the final-answer criterion; a wrong answer with an achieved intermediate criterion earns partial credit.
- Use an image only when indispensable. The contributor creates the image and any figure-generation code. Check legibility, labels and units. For an image import declare one supported task type, the creation tool, the image entry, and why the image carries essential information. Use an accepted image format in the actual uploader. Prefer PNG across both the form and the optional zip importer. Verify the image and rubric appeared after import.
- For an optional import, place `task.json` at the ZIP root with schema `summit-task-package-v1`. Include declared assets at the root under supported names and formats (image up to 5 MB, optional reference up to 10 MB). Follow the [delivery check](../SKILL.md#check-the-actual-delivery) on the finished archive. Confirm assignments, prompt type, options, rubric and rendered fields in the portal. Import fills the form and the contributor submits it.

## Earlier difficulty and editorial checks to confirm

| Gate | Interpretation of the supplied instructions |
|---|---|
| Weaker-model probe | 2 or 3 correct in 3 attempts triggers a too-easy return. Zero on this probe alone is not specified as a too-hard return. |
| Frontier difficulty | Eight independent attempts per model. Claude Opus 5.5 xhigh is in band at 1–5 correct; Gemini 4 Neon xhigh is in band at 1–2 correct. Meeting either band satisfies this part only. |
| Out-of-band results | Above both upper bounds is too easy. Zero on both is too hard. For mixed outcomes that meet neither band, record out of band and use the portal's actual reason. |
| Cutoffs | Any output cutoff on either frontier model triggers a return, including when counts would otherwise be in band. |
| Other official checks | The portal checks solution-hinted key alignment, quality, searchability, duplication and rubric consistency. An image item must fail to yield the correct answer on all three text-only ablation attempts. |
| Authorship and review | The contributor writes all final fields, generates any necessary image with permitted non-AI tools, and independently verifies the answer. AI can brainstorm topics or transcribe existing equations. The portal's writing check and two human reviews still apply. A rubric-only return also triggers review again. |

Do not predict an award from local checks, one blind solve, or an in-band pair of counts. Record the official status and each payment separately. Recheck the current payment terms in the contributor account.
