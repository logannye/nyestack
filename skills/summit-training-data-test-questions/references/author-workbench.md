# Biology and medicine author workbench

### Compare candidates before drafting

For a new item, start with a narrow, evidence-backed distinction within the assigned field. A useful source is a primary paper where a control changed the interpretation of a familiar observation. Pinpoint the result that supports the distinction. Readily searchable conclusions and questions whose answer is the name of an obscure finding make poor candidates. Use prior returns and first-attempt reasoning, when available, to identify approaches that solvers already handle. A rare term, recent publication or small literature cannot establish what a model saw in training.

For each candidate consider two questions privately (for contributor brainstorming, discuss the concepts only).

- **Would a generalist shortcut survive?** Try the strongest familiar explanation, quick lookup, visual cue or calculation suggested by the stem. Name the wrong conclusion it would produce, why it fits part of the evidence, and which specialist distinction overturns it. If stripping the niche names leaves an ordinary exercise with the same solution, choose another angle.
- **Would knowing the specialist fact give away the key?** Imagine the solver has the source result in front of them. Identify what they must still infer from the item's original evidence. Trace how interpreting one observation changes what another observation means, and which alternative the combination rules out. If the fact itself gives the answer, redesign. Change the decisive observation and check that the alternative can become correct. If two answers fit the original evidence, restore the premise or control that separates them. Extra arithmetic, longer prose and missing information do not supply this reasoning.

For example, naming the cause of a discrepancy between two clinical assays from a list of rare interferences is a recall task. A stronger design could use a case where two documented interferences predict the same initial discrepancy. Knowing both mechanisms would still leave the case unresolved until the solver interpreted how an independent method and a control each respond. Check that removing the critical observation restores the ambiguity and that the observed pattern selects exactly one explanation. Apply the same standard to a text case or a figure.

Use the following examples as starting ambiguities. Each still needs the candidate comparison above.

| Subfield | Starting ambiguity | Direction for a discriminating observation |
|---|---|---|
| Molecular biochemistry | Two reaction histories yield the same intact molecular mass. | Compare which fragment retains the label after a defined cleavage. Account for atoms added during readout. |
| Cell biology | The same steady-state abundance can follow altered production or altered turnover. | Consider which pool and time window a kinetic observation samples, and which normalization the assay uses. |
| Genomics | An apparent allele imbalance can arise from biological transcript loss or assay dropout. | Ask which molecules survive each processing step and what independent observation distinguishes the two sources of loss. |
| Clinical diagnostics | Pooled test performance changes when the mix of patients receiving a reference test changes. | Distinguish referred, tested, and verified patients. Choose an endpoint the stated observation process can support. |
| Neuroscience | A population-level response can reflect altered recruitment or response magnitude within recruited cells. | Consider a paired or cell-resolved observation and the cell population it conditions on. |

### Prompts for the author

- What one number, expression, or short identity should a specialist recover? Specify the object, time point, unit, precision, numerator and denominator where relevant.
- What biological knowledge makes the inference possible? Could an undergraduate obtain the answer by recognizing a term or running a small search?
- Name two explanations for the first observation. Which observation changes their predictions? Which plausible shortcut yields a different answer, and why would an expert reject it?
- Can you independently derive the key from the material a solver receives (the stem and any figure or answer choices)? For quantitative work, exhibit one feasible set of latent values and check mass balance, bounds and units. For a sharp bound, show attainability. For a diagnosis or classification, identify the observation separating the strongest alternative.
- Remove the decisive observation. Does the ambiguity return? Remove a decorative observation. Does the task still work? Keep clues that change the scientific inference.
- Which premises are established by peer-reviewed work? Which data are invented for the item? Check the paper and pinpoint the supporting figure, result or passage. Distinguish an inferred mechanism from direct experimental evidence.
- Which words are yours? Draft from your own observation notes, read it aloud, and replace shortcuts you would have to explain to a colleague. Explain when and what was measured before interpreting it. The final field needs one question.
- Search the core deduction and likely answer yourself. Compare with prior submissions for duplicate setups as well as wording. If an existing problem states the same deduction, choose a different inference.
- Use synthetic, nonidentifying clinical cases. Choose safe research questions, such as human physiology, measurement error, benign cell biology or diagnostic interpretation. Exclude CBRN/weaponization content.

### Blinded checks for an AI-authored item

Freeze the learner-facing stem, figure, answer choices if any, grading key and accepted variants before a run. Identify the version by an archive or content hash. Set the number of attempts per condition before reading answers. Give each fresh solver only the stem and permitted exhibit or choices. For image ablation, give a separate set of fresh solvers the identical text and choices with the image withheld. Keep answer-bearing captions, sources, filenames, hints and prior responses out of both inputs unless they are part of the actual learner-facing question.

Set the qualification target before opening any answers. Every finished training question should challenge frontier solvers on their first attempt. For a three-solver local screen, the default target is one correct, independently justified answer with the complete materials. For an image item also require zero of three correct with the figure withheld. Follow a different target if the user sets one. Under the default target, two or three correct with complete inputs calls for a substantive revision, even when nobody solves the image ablation. When all complete-input solvers miss, audit the key and supply evidence of answerability before running a revised version. Use fresh solvers after each substantive change. Keep unsuccessful versions and their counts visible in the report. Repeated testing of the same bytes until a favorable trio appears cannot qualify an item.

Score the first answer from each attempt against the frozen accepted forms. Record the correct count, total attempts, incomplete responses or cutoffs, and the interpretation that led to representative successes and misses. A correct answer obtained by reading off a label or following instructions in the stem counts as correct and also identifies a difficulty defect. Compare observed reasoning with the predicted shortcut. Audit a miss caused by ambiguous wording, a faulty key or missing information before drawing a difficulty conclusion. When results exceed the predeclared target, identify how solvers reached the key and redesign the scientific inference. When the same route succeeds across revisions, retire that setup and select a different one. Report each version and condition separately, identify the model or local proxy used, and reserve portal thresholds and verdicts for actual portal runs. Apply this procedure to AI-authored items. The contributor independently verifies a contributor-authored paid entry.

### Respond to the portal's evidence

| Observed return | Author's next check |
|---|---|
| Too easy | Use any returned reasoning or counts to identify how the key was recoverable. If only the verdict is available, label the suspected shortcut as a hypothesis. Reapply both candidate comparisons before developing a replacement. Retire the inference if the same shortcut survives revisions. |
| Too hard or ambiguous | Find the missing distinction, undefined population, unstable fact or unmentioned measurement assumption. Restore the smallest observation needed to make one answer defensible. |
| Output cutoff | Shorten bookkeeping, remove redundant states and simplify arithmetic while preserving the biological decision. |
| Key or rubric mismatch | Independently rederive from the frozen stem, reconcile the canonical key, variants, precision and final criterion, then recheck after typesetting. |
| Duplicate or searchable | Change the underlying scientific deduction and independently author new wording. Synonym substitution leaves the original task recognizable. |
| Figure ablation | Check which required fact is available only in the figure. If the text alone suffices, use the text-only route or redesign the experiment. |

Use the actual portal outcome for the revision. Keep any ledger private: item/version, scientific inference, returned gate and counts if provided, revision decision, final verdict and payout only when observed.
