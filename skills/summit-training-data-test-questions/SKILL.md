---
name: summit-training-data-test-questions
description: Design and review self-contained AfterQuery Summit biology and medicine reasoning questions. Track private submission history, analyze returns and check import packages.
---

# Summit Training Data Test Questions

Route by the requested deliverable. A request for a finished item, a full submission package, or the same completed format as last time calls for the complete item below, including when it follows brainstorming for Summit. When the contributor wants help authoring their own entry, use the contributor workflow. Check any supplied portal instructions against the [rules and review guide](references/summit-rules.md).

## Apply the current rules and prior lessons

Design **Reasoning only**. Include every necessary specialist fact or make it derivable from the given evidence. Citations support the science. A solver must be able to set them aside. Check the live guide for the permitted scope of assistance and any changed requirements.

For every new design or substantive revision, first follow the [private review](references/review.md). Run `python3 -IB scripts/history.py lessons` and `python3 -IB scripts/history.py summary` from the skill directory. Use the closest comparable prior outcomes to choose the inference. Keep all private records outside the repository, learner inputs and submission materials. Record the predicted mistake before testing. For returns and approvals, append the actual finding to the correct version, read it back and identify the lesson for the next design. Keep notation-only and mechanical import checks read-only.

## Separate the item from the private handoff

Apply this to new questions, revisions, returns, copied templates and manual entry. Write every editable field in the [contributor's voice](#preserve-the-contributors-voice). Include only the scientific item and the fields Summit requests. Keep mentions of AI, authorship labels, disclosures about drafting, style notes, solver results and review commentary out of the item. This includes copyable text, references, captions, attachments, filenames, metadata and ZIP comments. Put citations in `references`. State the observations and assumptions in the question. Preserve source titles, attribution, actual tools used and scientific facts.

Keep an accurate account of assistance in the private conversation, outside any copyable fields or ZIP. Flag any restrictions privately before submission. Carry the account forward through edits. Never claim the contributor wrote generated material. If the assignment requires a declaration, flag it separately for the contributor to complete truthfully. If a required disclosure belongs inside the item or the assistance exceeds the assignment's scope, explain the conflict and keep the draft for review. Do not suppress a required statement or attest on the contributor's behalf.

## Refine an existing draft

When asked to polish prose, return the edited passage. Apply the [exam stem review](#write-the-question-as-an-exam-stem) to the question. Improve grammar, concision and flow in the author's voice. Preserve the observations, sequence of events, numerical precision, units, biological qualifiers, intended inference and grading criteria. If a phrase admits two scientific readings, edit the clear passages and flag that phrase for the author. Recheck the edited fields against the original for changes in meaning or clues to the answer.

Use direct copyediting for working drafts and wherever the assignment permits it. For a live paid entry, use the editorial scope documented for that assignment. Where the contributor must write the final wording, give any permitted quality feedback as specific locations and issues the author can resolve in their own words. Honor restrictions on sharing drafts with a model. Apply the same scope across routine revisions without asking for confirmation again. Describe the actual contribution when authorship matters and preserve the origin of previously generated material.

## Write the question as an exam stem

Apply this review to every new or revised question, text or image, before blinded checks and again on the final text for paste or import. In the stem, the exam format takes precedence over conversational habits. Keep the contributor's vocabulary, emphasis and cadence within that format.

- Treat each stem as a hypothetical exam vignette. Lead with the patient, specimen, experiment or finding. Avoid “simulated,” “in a simulation” and similar framing throughout the stem. The exam format ordinarily makes the hypothetical setting clear. Use “hypothetical” only where needed for clarity.
- State stipulated values and conditions directly. For example, “In this simulation the sampling rate is fixed” becomes “The sampling rate is fixed.” If a calculation depends on a model, state its rules and distinguish predictions from measurements. Never attribute invented observations to a real patient or a published study.
- Put the givens first. Use formal, grammatical, impersonal sentences. Make the observation, instrument, condition or measured quantity the subject. Omit backstory and first-person accounts of the investigators' actions. For example, “We can record only the distal signal” becomes “Only the distal signal is recordable.” Preserve the distinction between what was measurable and what was measured.
- Keep the experimental conditions and assumptions needed for a unique answer. State inclusion criteria and definitions as givens. Reserve instructions about how to solve the problem and intermediate steps for the worked solution.
- Typeset symbols in LaTeX as the field uses them. Define each symbol and reference point, then use it consistently in prose, tables and figures. Give every dimensional quantity a unit. A shared unit is sufficient for a clearly labeled group of values. Preserve precision, signs, indices and dimensionless ratios.
- End with one precise, closed-ended question. Include the required answer form, units and precision in that ask. Check that no second task follows it.

## Choose for difficulty before drafting

For every new design, redesign and brainstorming request, compare plausible angles with the [candidate comparisons](references/author-workbench.md#compare-candidates-before-drafting). Ask **would this still be difficult if the solver had every relevant biological fact?** Supply those facts before testing. Favor original observations that force an expert to reconcile interacting mechanisms. Identify a persuasive wrong inference and the precise evidence that rules it out. Change or remove that evidence to test its role. Difficulty must survive a search for valid shortcuts. Redesign an easy inference before writing fields or making a figure.

## Create a complete item

1. If the user refers to a previous format, locate that item in the available files or chat history. Reuse its field names, order, answer type and file layout where compatible with the new request. Reuse only its structure. If the example cannot be found, disclose the fallback and use the Summit fields in the review guide. For the established copyable format, put Question, Answer key, Worked solution and Grading rubric in separate blocks in that order. Give the plain-text equivalent beside a LaTeX key.
2. Use the [voice review](#preserve-the-contributors-voice) for every complete item. Write one self-contained question with an explicit answer format. Choose feasible observations that distinguish two plausible biological interpretations. Keep the vignette's givens distinct from the findings of the peer-reviewed sources cited in support of the inference.
3. In an image item, make the decisive observation require specialist interpretation. Identify what the instrument or anatomy makes visible, which alternative fits the first reading, and which feature in the figure distinguishes it. Try solving by ordinary chart reading, pattern matching or arithmetic using only the operations named in the stem. If that recovers the key, revise the biological inference. Supply the acquisition conditions needed for a fair reading and reserve the interpretation for the solution. Create the figure, inspect its labels and units at delivery size, and check that removing it leaves the stem underdetermined.
4. Supply the bare answer key, any accepted variants, a numbered worked solution, sources, and 3–5 distinct yes/no rubric criteria totaling 10 points. State the key in the unique highest-weight final-answer criterion. Rederive the answer from the finished stem and figure, check the rubric arithmetic, and apply the [LaTeX conventions](references/latex.md).
5. Finish the voice review before freezing the item. Where permitted use [blinded first attempts](references/author-workbench.md#blinded-first-attempts). Evaluate the reasoning behind each success and miss, including lucky matches. Report raw and justified matches separately with the full denominator. Test image necessity with the figure withheld. Keep solver details in the private handoff.
6. For an import request, build a fresh ZIP from the final fields and declared assets only. [Check the actual delivery](#check-the-actual-delivery) after every export. Generating the package grants no authority to submit it.
7. Before recommending any version, complete the [ten review checks](references/review.md#decide-on-the-exact-version) and save the decision privately. Advance for final contributor review only with supporting evidence. Revise or retire a version with an open check. A local score alone cannot qualify it. Record anything untested and distinguish portal preview from a local check.

## Support a contributor-authored item

1. For brainstorming, propose two or three angles using the [author workbench](references/author-workbench.md). Recommend the strongest eligible one and explain why it is more likely to challenge a frontier solver. Stay at the level of concepts and possible discriminating observations. The contributor develops the actual item.
2. For coaching on a chosen angle, use the relevant workbench prompts. The contributor creates their measurements, wording, figure, key, solution and rubric, and independently verifies the answer. If they next ask you to create those deliverables, switch to the complete-item workflow and explain the change of authorship in the private handoff.
3. For notation-only requests, use the [LaTeX conventions](references/latex.md). Preserve the prose and the mathematical content exactly. If the user also asks for a prose edit, apply the draft-editing guidance to the requested passages. Resolve a genuinely ambiguous sign, exponent, unit, or position with the author. Deliver raw field text they can paste. The contributor checks the rendered result and rederives the answer independently. Do not solve, check the scientific answer with another model, or use an external service to score authorship.
4. For a supplied Biology/Medicine import file, [check the actual delivery](#check-the-actual-delivery) and report the affected field and repair. Preserve the original file. For multiple choice, confirm that the first option is the intended key on import. For an image item, inspect the actual image, its labels and its necessity.
5. For a return, start with the actual portal finding and [record the outcome](references/review.md#record-and-revisit). [Review the evidence](references/author-workbench.md#respond-to-the-portals-evidence) for both successes and misses. Distinguish suspected causes from observed attempts. Offer conceptual changes for a difficulty return, or mechanical repairs for formatting. Keep the previous revision and the observed disposition distinct from the new one. The contributor uses the live preview and submits through Summit.

## Preserve the contributor's voice

Use a slightly more polished, professional version of the contributor's voice in every editable field. Before writing, privately consult their latest corrections, comparable writing and authorized preferences. Give current directions priority. A previous generated answer can supply the format. Use only the contributor's words as evidence of their voice. If examples are sparse, stay close to the supplied wording and mention the limitation privately.

Keep their technical vocabulary, cadence, emphasis and order of explanation. Introduce a measurement as they would, specify its reference point and preserve how confidently they draw the inference. Correct grammar and trim filler. Keep a deliberate repetition when it distinguishes two similar observations. Do not invent imperfections, personal experience or clinical observations. Use [impersonal exam prose](#write-the-question-as-an-exam-stem) for the stem and the contributor's direct explanatory style for the solution.

Read the stem, answer choices, solution steps, rubric, wrong answers, raw subject, figure labels, captions and explanatory metadata together. Replace stock openings and repeated explanations with the observation or calculation the contributor would lead with. Check the same terms refer to the same events throughout. Preserve bare keys, accepted variants, precision, objective grading conditions, citations and schema values. Compare the final text against the evidence and the author's draft. A voice edit must leave the science and difficulty intact. The contributor judges the fit.

Use the author's latest text as the baseline for edits. For a notation-only request, change only the designated math spans and compare the surrounding wording, numbers, units and order before returning it. Flag stem issues separately in a notation-only task. For prose edits, preserve chronology and favored technical terms. Keep the author's explanation of why a measurement matters in the solution. Keep private samples, patient data, keys and unreleased items out of public repository changes.

## Check the actual delivery

Read the exact export for drafting or editing commentary, including statements about AI assistance or writing. Keep optional process notes in the private handoff. Never remove a required disclosure, alter attribution or misrepresent the origin of text or figures. Check the actual filenames, embedded metadata and rendered attachments manually. A clean text scan cannot certify those surfaces or prove what was submitted.

From the skill directory run `python3 scripts/preflight.py /path/to/item.zip` on the final archive or `python3 scripts/preflight.py /path/to/task.json` for a standalone file. This read-only check covers formatting, first-person narration and simulation wording in stem prose, familiar draft labels and the ZIP inventory. Review every final field and attachment, including any rendered figure, reference document and embedded metadata. Check manual paste blocks the same way. No checker establishes voice, catches every editorial note, or verifies scientific correctness, originality, eligibility or portal rendering. If an issue appears, correct the source within the authorized scope, rebuild and check the result again.

## Report what was established

Report the requested item and its checks, or the specific brainstorming or formatting result. Record portal status only when observed. Distinguish local mechanics, the contributor's independent scientific sign-off, official acceptance, and actual payment. Give a rate only with its denominator, source and item version. A portal decision or payment receipt is the evidence for those respective outcomes.
