# Independent task format and destination rules

The default is an independently authored training or evaluation item. Use the existing five-section structure and v1 field names for interoperability. A lab may specify another import format or grading policy. Confirm that separately before promising compatibility. Full model-assisted writing and answer verification are available for independent work.

## Complete the five sections

Follow this order for each handoff. Keep selection labels outside learner-facing text. Replace example values with the actual choices for the item. Include markup in the character counts.

### 1. Classification

- **Category** — Biology/Medicine. Choose one **Subdomain** from “Clinical medicine & diagnostics”, “Molecular & cell biology, genomics”, “Neuroscience”, “Ecology & plant biology” or “Other (specify)”. Enter the actual **Raw subject** separately.
- **Reasoning or knowledge** — Explicitly select **Reasoning**. In the private review, name the observations that must be reconciled and why recall or a routine calculation fails.
- **Modality** — Select Text-only when the stem stands alone. Use an image only for essential visual evidence. Use original or properly licensed assets. Check the [rendered exhibit](author-workbench.md#separate-reading-from-reasoning).

### 2. Question & answer key

- **Question text** — 30–3,000 characters. Ask one closed-ended, original, self-contained graduate-level question with a stable answer. Specify form, units, order and precision where relevant. Separate observations from background. Check primary sources and rule out search, brute force and undergraduate shortcuts.
- **Answer format** and **Correct answer** — Give one bare canonical answer (up to 5,000 characters per answer). For Exact-match / short answer, specify optional **Answer precision** consistently with the ask. Use **Also accepted** only for equivalent representations. A distinct defensible answer requires revision.
- **How the answer is graded** — Select the matching programmatic check. Examples include Number, Whole number, Exact fraction, Molecular formula, Expression (checked for equivalence), Chemical structure (SMILES), Short text, Ordered list of numbers, Ordered list of whole numbers, Set of whole numbers (any order), and Several labelled parts. For example, use Exact fraction for an exact fractional answer and Whole number for a count. Check the generated key and rendered math. For multiple choice, verify the choices and unique key.

### 3. Solution

Give a numbered derivation in 50–30,000 characters. Define variables, show consequential steps and units, and use SI or a stated field convention. Check the full calculation by hand. State each deciding premise in the question or exhibit. Explain why it matters in the solution. Keep assessment commentary private.

### 4. Grading rubric

Write 3–5 distinct yes/no criteria totaling 10 points. Mark exactly one **Final-answer criterion**, state the key in it and give it the unique highest weight (usually 5). State what earns partial credit and allow valid alternative derivations. **Common wrong answers** are optional. Exclude equivalent forms and investigate any defensible rival.

### 5. Sources

Select exactly one answer origin using the test below. Preserve citations and attribution. **Source file** is optional. When attaching one, identify the location of the supporting evidence. Keep this reviewer material separate from the learner's exhibit.

## Where the answer comes from

Ask **what establishes the answer for this specific case?** Trace the decisive step to its origin. The presence of references, a newly written stem, a redrawn figure or an invented patient alone cannot settle this choice.

| Select | Decision and evidence |
|---|---|
| **Original** | The solution derives the key from the question's own stipulations and observations. No published source supplies the deciding result. For example, a paper explains how an assay works, while invented paired observations and controls uniquely identify a sample. Cite the paper as background where appropriate. |
| **Published source** | The answer rests on a specific published finding, data table, standard, text, paper, statute, case or documentation. For example, an invented specimen must be classified using a published standard's actual decision table. Reproducing its relevant rows makes the problem self-contained and preserves the table's published origin. Give the DOI or URL and pinpoint the section, page, equation, table, figure or software version that establishes the result. |

Test answerability separately. Hide the references and any reviewer-only file. If a necessary rule or value disappears, supply it in the question or exhibit and reassess difficulty. A direct lookup remains ineligible under either source label. If the source is unclear, identify the missing evidence and resolve it before recommending the item. Record the reason privately in [classification](review.md#decide-on-the-exact-version).

## Build an independent package

Use UTF-8 JSON. The only top-level keys are `schema_version` with the literal value `summit-task-package-v1` and `task` with the item object. The historical version string identifies the file layout. It never selects an assignment. Use one root `task.json` per ZIP.

| Section | Fields in `task` |
|---|---|
| Classification | `domain` = `biology_medicine`. Use `field` = `clinical_diagnostics`, `molecular_cell_genomics`, `neuroscience`, `ecology_plant` or `biology_other`. Put the specific raw subject in `subdomain`. For text use `modality` = `text_only`, `taskType` = `not_applicable`, no image. |
| Stem and key | `questionText`, `answerType` = `exact_match`, `finalAnswer` = one-element string array, `acceptableAnswerVariants` = string array, `multipleChoiceOptions` = empty array. Set `answerPrecision` to `{"kind":"none"}` or give `kind` = `decimal_places` or `significant_figures` and integer `digits`. |
| Solution | `solution` contains the worked derivation as one string. |
| Rubric | `rubric.criteria` is an array. Give each row a unique string `id`, `description`, numeric `points` and Boolean `isFinalAnswer`. Use a string array for `rubric.commonWrongAnswers`. |
| Sources | Use a string for `references`. Describe the derivation or identify the sources and what they establish. Keep real citations even when the key is Original. |

For `multiple_choice`, store the correct option first followed by plausible distractors. Omit `finalAnswer` and `acceptableAnswerVariants` or leave both empty. Never deliver that option order as the blind learner view. For an image use `image_reference`, the appropriate v1 `taskType` from [the checker](../scripts/preflight.py), `image.entry`, `imageCreationTool` and `imageNecessityExplanation`. A supporting document uses `referenceFile.entry`. Use a permitted root name such as `image.png` or `reference.txt`. Use only assets cleared for the intended distribution. Keep local paths and original private filenames out of metadata.

The five sections are conceptual. Keep Reasoning, the grading type and answer origin in the accompanying handoff unless the chosen schema has explicit fields for them. Never invent keys or insert a portal ID. Preserve any actual buyer-required disclosures in the agreed channel. The default export does not bundle scoring logs, private history, an index, prompts for reviewers or arbitrary sidecars. Run the [builder and readback](../SKILL.md#build-and-check-the-zip). For buyer formats outside this profile validate against their schema separately.

## AfterQuery Summit only

Apply this section solely to an actual AfterQuery assignment or an explicit check of its portal requirements. For that assignment follow the [current contributor guide](https://experts.afterquery.com/projects/summit/instructions). The version below reflects the December 2026 guidance. Check for changes before relying on it. Discuss only permitted concepts and possible discriminating observations when brainstorming. Do not turn a request to polish or finish a live entry into unrestricted authorship.

For paid Summit work, limit AI assistance to brainstorming topics or angles and transcribing the contributor's existing equations into LaTeX without changing the content. The contributor writes the final question, answer, solution and rubric and independently verifies the answer. The guide prohibits model verification of the answer, generated submission text or images, and paraphrasing published problems with a model. It warns that generated submission text can result in rejection and removal from the project.

Use the [draft-editing workflow](../SKILL.md#write-the-question-as-an-exam-stem) for private practice or where expressly permitted. Record any change in the assignment's terms with its source and scope.

For a Summit return, consult [the private review](review.md#record-and-revisit), preserve the observed outcome and apply the [return guidance](author-workbench.md#respond-to-the-portals-evidence). Run `python3 -IB scripts/preflight.py --profile summit /path/to/item.zip` for the read-only portal checklist. On import confirm Reasoning, source selection, subject, grading type, precision and all rendered fields. For a figure the contributor creates the image and any generation code. For a source file upload it before entering the verification location. The portal marks a response correct if it meets the final criterion, partially correct if it meets only intermediate criteria and incorrect if it meets none. The contributor verifies and submits. Do not reuse a paid entry, confidential data or restricted material in an independent collection without confirmed rights.

### Summit difficulty and editorial checks

| Gate | Interpretation of the supplied instructions |
|---|---|
| Weaker-model probe | GPT-6.1 Sol at high effort makes 3 attempts. Summit returns the question as too easy if at least 2 answers are correct. |
| Frontier difficulty | After the probe clears, Gemini 4 Neon at xhigh effort makes 8 attempts. Zero, one or two correct answers meet the target. |
| Cutoffs | Any attempt cut off at the output limit triggers a return, even with in-band counts. |
| Other official checks | Check that a specialist can solve the problem by hand. Test the strongest alternative reading. The portal checks consistency, source support, searchability and the reasons for missed attempts. Confirm the current image rules in the guide. |
| Authorship and review | Apply the [assistance limits](#afterquery-summit-only) before drafting and before export. A successful import or writing check cannot establish eligibility. |

Do not predict an award from local checks, one blind solve or an in-band count. Record the official status and each payment separately. Recheck the current payment terms in the contributor account.
