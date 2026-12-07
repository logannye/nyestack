---
name: summit-training-data-test-questions
description: Design challenging graduate biology and medicine assessment items for Summit. Use for topic brainstorming, difficulty returns, contributor-owned wording, LaTeX transcription, task.json format checks, or generating explicitly internal practice items.
---

# Summit Training Data Test Questions

Start with the destination. Treat a Summit submission, a returned item, a request for payout, or an unspecified destination as live contributor work. Use internal practice only for an explicitly non-submission exercise. Reuse an established destination in follow-ups. Check the current contributor instructions against the [rules and review guide](references/summit-rules.md) when they are supplied.

## Develop a live item

1. Identify the subfield and the biological inference the contributor wants to test. If the topic is open, propose two or three angles using the [author workbench](references/author-workbench.md). For each, name the competing interpretations, the kind of observation that could separate them, and why a specialist would care. Leave the measurements, question, key, solution, and rubric for the contributor to create.
2. When an angle is chosen, return only the relevant blank workbench prompts. Let the contributor derive the key and write the scientific narrative in their own words. Do not supply finished submission fields, synthetic values chosen to produce an answer, a disguised paraphrase, a replacement sentence in the contributor's voice, or AI-written figure code. An existing model-authored draft remains practice material. Editing its style or running format checks does not change its origin.
3. For author-supplied equations or notation, use the [LaTeX conventions](references/latex.md). Preserve the prose and the mathematical content exactly. Resolve a genuinely ambiguous sign, exponent, unit, or position with the author. Deliver raw field text they can paste. The contributor checks the rendered result and rederives the answer independently. Do not solve, check the scientific answer with another model, or use an external service to score authorship.
4. When the contributor supplies a completed Biology/Medicine import file, run the mechanical check from the skill directory: `python3 scripts/preflight.py /path/to/task.json`. It reads the file without changing or transmitting it. Report the affected field and repair needed. For multiple choice, confirm that the first option is the intended key on import. For an image item, inspect the actual uploaded image, its labels and its necessity. The checker reads JSON metadata only. A local check cannot establish scientific correctness, originality, eligibility, or how the portal will render an expression.
5. For a return, start with the actual portal finding. Identify the specific assumption or check the contributor should revisit. Offer conceptual changes for a difficulty return, or mechanical repairs for formatting. Keep the previous revision and the observed disposition distinct from the new one. The contributor uses the live preview and submits through Summit.

## Preserve the contributor's voice

Keep an untouched copy of the author's latest text. For a notation request, change only the designated math spans and compare the surrounding wording, numbers, units and order before returning it. Retain first person, chronology, favored technical terms and the author's own explanation of why a measurement matters. Do not impose these as a recurring template. If an editorial decision is needed, identify the passage and ask what the author means. Keep private samples, patient data, keys and unreleased items out of public repository changes.

## Generate an internal practice item

Label the output **AI-authored internal practice**. Apply the same item-format and grading rules in [the review guide](references/summit-rules.md) and the same raw math notation in [the LaTeX guide](references/latex.md). Select one angle and construct a feasible set of observations. Ask for exactly one answer in the stem. Put derivations and explanations in the numbered solution. Return a bare key, sources, and 3–5 distinct yes/no rubric rows worth exactly 10 points total. State the actual key in the one highest-weight final-answer row. Before delivery, sum the weights, count the targets in the stem, and check each math delimiter. Revise any failed field. For voice, follow explicit preferences and user-identified original samples: use the author's level of precision, explain why each inference follows, and prefer terms that an expert in that subfield would actually use. Credit the generated draft as AI-authored. Separate published findings from hypothetical measurements. Check a competing explanation and test whether the proposed observations distinguish it. If performing a blind practice solve, show the solver only the stem; record the outcome and the number of attempts. Never use this route to verify or manufacture an entry for the paid portal.

## Report what was established

For live work, report the concrete brainstorming result or field-level formatting findings, outstanding contributor checks, and any **observed** portal status. Distinguish local mechanics, the contributor's independent scientific sign-off, official acceptance, and actual payment. Give a rate only with its denominator, source and item version. A portal decision or payment receipt is the evidence for those respective outcomes.
