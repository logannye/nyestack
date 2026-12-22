# Summit rules and review

Use the current assignment and portal checklist. This guide incorporates the December 19, 2026 team update and the December 21 feedback and five form screenshots. Confirm later changes in the live form.

- **Reasoning only.** Knowledge questions are no longer eligible. Provide or make derivable every necessary research result, correlation, convention, table value and identifier. A citation alone cannot supply a premise. If all facts together reveal the key immediately, redesign the inference.
- **Previously approved tasks.** Where eligible, update the work to current standards and submit as a net-new task. Keep the earlier approval intact. A duplicate flag ends that resubmission. Do not try wording changes to evade it. Regular returned tasks still follow their actual return instructions.
- **Fair misses.** AfterQuery returns tasks when image-reading errors cause misses, the solution exceeds reasonable hand arithmetic or a competing answer remains defensible. Apply the [figure and hand checks](author-workbench.md#separate-reading-from-reasoning) before interpreting attempt counts.

The assistance rules and difficulty targets below reflect the [expert guide](https://experts.afterquery.com/projects/summit/instructions) checked December 19, 2026. Verify the current assignment before relying on these details.

## Exam prose on every submission

The December 13, 2026 reviewer feedback applies to the question stem. Follow the [exam stem review](../SKILL.md#write-the-question-as-an-exam-stem) for new items, returns and imported content. Check formal, impersonal grammar, givens before the single ask, consistent field notation and units on dimensional quantities. Remove backstory and instructions about the solution method.

NyeStack's editorial default is a hypothetical vignette. The local preflight flags common first-person phrasing and simulation wording in stem prose. Read the full vignette in context, including any quoted text, math and code that the prose check skips. Preserve the distinction between assumed conditions, model predictions and empirical findings.

## Editorial assistance in NyeStack

For paid Summit work, limit AI assistance to brainstorming topics or angles and transcribing the contributor's existing equations into LaTeX without changing the content. The contributor writes the final question, answer, solution and rubric and independently verifies the answer. The guide prohibits model verification of the answer, generated submission text or images, and paraphrasing published problems with a model. It warns that generated submission text can result in rejection and removal from the project.

Use the [draft-editing workflow](../SKILL.md#refine-an-existing-draft) for private practice or where expressly permitted. Record any change in the assignment's terms with its source and scope.

## Complete the five sections

Follow this order for each handoff. Keep selection labels outside learner-facing text. Replace example values with the actual choices for the item. Count markup in text fields and use the live counter at boundaries.

### 1. Classification

- **Category** — Biology/Medicine. Choose one **Subdomain** from “Clinical medicine & diagnostics”, “Molecular & cell biology, genomics”, “Neuroscience”, “Ecology & plant biology” or “Other (specify)”. Enter the actual **Raw subject** separately.
- **Reasoning or knowledge** — Explicitly select **Reasoning**. In the private review, name the observations that must be reconciled and why recall or a routine calculation fails.
- **Modality** — Select Text-only when the stem stands alone. Use an image only for essential visual evidence. The contributor creates the figure and any generation code. Check the [rendered exhibit](author-workbench.md#separate-reading-from-reasoning). The form suggests around 20% text-only across items and sets no quota.

### 2. Question & answer key

- **Question text** — 30–3,000 characters. Ask one closed-ended, original, self-contained graduate-level question with a stable answer. Specify form, units, order and precision where relevant. Separate observations from background. Check primary sources and rule out search, brute force and undergraduate shortcuts.
- **Answer format** and **Correct answer** — Give one bare canonical answer (up to 5,000 characters per answer). For Exact-match / short answer, specify optional **Answer precision** consistently with the ask. Use **Also accepted** only for equivalent representations. A distinct defensible answer requires revision.
- **How the answer is graded** — Select the matching programmatic check. The screenshot lists Number, Whole number, Exact fraction, Molecular formula, Expression (checked for equivalence), Chemical structure (SMILES), Short text, Ordered list of numbers, Ordered list of whole numbers, Set of whole numbers (any order), and Several labelled parts. For example, use Exact fraction for an exact fractional answer and Whole number for a count. Check the generated key and LaTeX preview. For multiple choice, verify the choices and unique key.

### 3. Solution

Give a numbered derivation in 50–30,000 characters. Define variables, show consequential steps and units, and use SI or a stated field convention. Check the full calculation by hand. State each deciding premise in the question or exhibit. Explain why it matters in the solution. Keep assessment commentary private.

### 4. Grading rubric

Write 3–5 distinct yes/no criteria totaling 10 points. Mark exactly one **Final-answer criterion**, state the key in it and give it the unique highest weight (usually 5). The portal marks a response correct if it meets that criterion, partially correct if it meets only intermediate criteria, and incorrect if it meets none. **Common wrong answers** are optional. Exclude equivalent forms and investigate any defensible rival.

### 5. Sources

Select exactly one answer origin using the test below. Preserve citations and attribution. **Source file** is optional. When attaching one, upload it first and complete the explanation of where to find or verify the answer. Keep this reviewer material separate from the learner's exhibit.

## Where the answer comes from

Ask **what establishes the answer for this specific case?** Trace the decisive step to its origin. The presence of references, a newly written stem, a redrawn figure or an invented patient alone cannot settle this choice.

| Select | Decision and evidence |
|---|---|
| **Original** | The solution derives the key from the question's own stipulations and observations. No published source supplies the deciding result. For example, a paper explains how an assay works, while invented paired observations and controls uniquely identify a sample. Cite the paper as background where appropriate. Citations are optional in the form for this selection. |
| **Published source** | The answer rests on a specific published finding, data table, standard, text, paper, statute, case or documentation. For example, an invented specimen must be classified using a published standard's actual decision table. Reproducing its relevant rows makes the problem self-contained and preserves the table's published origin. Give the DOI or URL and pinpoint the section, page, equation, table, figure or software version that establishes the result. |

Test answerability separately. Hide the references and any reviewer-only file. If a necessary rule or value disappears, supply it in the question or exhibit and reassess difficulty. A direct lookup remains ineligible under either source label. If the source is unclear, identify the missing evidence and resolve it before recommending the item. Record the reason privately in [classification](review.md#decide-on-the-exact-version).

## Import and final review

For an optional import, [review the staged item](../SKILL.md#review-every-item-before-creating-the-zip). Use the documented `summit-task-package-v1` schema with one root `task.json`. For exact match put one key in `finalAnswer` and equivalents in `acceptableAnswerVariants`. For multiple choice put the sole correct option first among 5–12 distinct options. Declare image type, creation tool, entry and necessity for an image task. Include only declared supported root assets (image up to 5 MB, optional reference up to 10 MB). Prefer PNG for compatibility.

[Check the finished archive](../SKILL.md#check-the-actual-delivery). Do not invent ZIP fields for portal selections. Give the contributor the selections alongside the ZIP. Confirm **Reasoning** and the chosen **Original** or **Published source** again in the live form after import or manual entry. Check all five sections, especially grading type, options, precision, rendered math, image, rubric and source locator. The contributor submits separately.

## Difficulty and editorial checks

| Gate | Interpretation of the supplied instructions |
|---|---|
| Weaker-model probe | GPT-6.1 Sol at high effort makes 3 attempts. Summit returns the question as too easy if at least 2 answers are correct. |
| Frontier difficulty | After the probe clears, Gemini 4 Neon at xhigh effort makes 8 attempts. Zero, one or two correct answers meet the target. |
| Cutoffs | Any attempt cut off at the output limit triggers a return, even with in-band counts. |
| Other official checks | Check that a specialist can solve the problem by hand. Test the strongest alternative reading. The portal checks consistency, source support, searchability and the reasons for missed attempts. Confirm the current image rules in the guide. |
| Authorship and review | Apply the [assistance limits](#editorial-assistance-in-nyestack) before drafting and before export. A successful import or writing check cannot establish eligibility. |

Do not predict an award from local checks, one blind solve or an in-band count. Record the official status and each payment separately. Recheck the current payment terms in the contributor account.
