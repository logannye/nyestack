---
name: summit-training-data-test-questions
description: Create complete Summit-format biology and medicine questions with figures, answer keys, worked solutions and rubrics. Also use for brainstorming, contributor-owned notation, difficulty returns and import checks.
---

# Summit Training Data Test Questions

Route by the requested deliverable. A request for a finished item, a full submission package, or the same completed format as last time calls for the complete item below, including when it follows brainstorming for Summit. When the contributor wants help authoring their own entry, use the contributor workflow. Check any supplied portal instructions against the [rules and review guide](references/summit-rules.md).

## Create a complete item

1. If the user refers to a previous format, locate that item in the available files or chat history. Reuse its field names, order, answer type and file layout where compatible with the new request. Reuse only its structure. If the example cannot be found, disclose the fallback and use the Summit fields in the review guide. For the established copyable format, put Question, Answer key, Worked solution and Grading rubric in separate blocks in that order. Give the plain-text equivalent beside a LaTeX key.
2. Write a self-contained question with one explicit target and answer format. Choose a feasible set of observations that distinguishes two plausible biological interpretations. Identify hypothetical data and cite the peer-reviewed evidence supporting the inference. Match the user’s stated level of technical detail and explain which observation distinguishes the strongest alternative.
3. For an image-based request, create and deliver the actual figure. Render and inspect it at its intended size. Check that labels and units are legible, that a solver can read the decisive evidence in the image, and that removing it leaves the stem underdetermined.
4. Supply the bare answer key, any accepted variants, a numbered worked solution, sources, and 3–5 distinct yes/no rubric criteria totaling 10 points. State the key in the unique highest-weight final-answer criterion. Rederive the answer from the finished stem and figure, check the rubric arithmetic, and apply the [LaTeX conventions](references/latex.md). For an import package, run `python3 scripts/preflight.py /path/to/task.json` from the skill directory and check the archive contains every referenced asset.
5. Mark generated items **AI-authored** in the delivered material. For an internal practice request use **AI-authored internal practice**. For a requested blind practice solve, show only the learner-facing stem, figure and any answer choices, then record the outcome and attempt count. For a Summit submission request, deliver the complete item and explain how the documented contributor-authorship rules apply to its text and figure. Preserve that provenance through revisions. Generating the package grants no authority to upload it or attest to contributor authorship.

## Support a contributor-authored item

1. For brainstorming, propose two or three angles using the [author workbench](references/author-workbench.md). For each, name the competing interpretations, an observation that could separate them, and why a specialist would care.
2. For coaching on a chosen angle, use the relevant workbench prompts. The contributor creates their measurements, wording, figure, key, solution and rubric, and independently verifies the answer. If they next ask you to create those deliverables, switch to the complete-item workflow and identify the generated material as AI-authored.
3. For author-supplied equations or notation, use the [LaTeX conventions](references/latex.md). Preserve the prose and the mathematical content exactly. Resolve a genuinely ambiguous sign, exponent, unit, or position with the author. Deliver raw field text they can paste. The contributor checks the rendered result and rederives the answer independently. Do not solve, check the scientific answer with another model, or use an external service to score authorship.
4. When the contributor supplies a completed Biology/Medicine import file, run the mechanical check from the skill directory: `python3 scripts/preflight.py /path/to/task.json`. It reads the file without changing or transmitting it. Report the affected field and repair needed. For multiple choice, confirm that the first option is the intended key on import. For an image item, inspect the actual uploaded image, its labels and its necessity. The checker reads JSON metadata only. A local check cannot establish scientific correctness, originality, eligibility, or how the portal will render an expression.
5. For a return, start with the actual portal finding. Identify the specific assumption or check the contributor should revisit. Offer conceptual changes for a difficulty return, or mechanical repairs for formatting. Keep the previous revision and the observed disposition distinct from the new one. The contributor uses the live preview and submits through Summit.

## Preserve the contributor's voice

Keep an untouched copy of the author's latest text. For a notation request, change only the designated math spans and compare the surrounding wording, numbers, units and order before returning it. Retain first person, chronology, favored technical terms and the author's own explanation of why a measurement matters. Do not impose these as a recurring template. If an editorial decision is needed, identify the passage and ask what the author means. Keep private samples, patient data, keys and unreleased items out of public repository changes.

## Report what was established

Report the requested item and its checks, or the specific brainstorming or formatting result. Record portal status only when observed. Distinguish local mechanics, the contributor's independent scientific sign-off, official acceptance, and actual payment. Give a rate only with its denominator, source and item version. A portal decision or payment receipt is the evidence for those respective outcomes.
