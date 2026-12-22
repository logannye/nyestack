# Biology and medicine author workbench

### Compare candidates before drafting

For a new item, start with the [prior outcomes](review.md#start-with-the-closest-prior-result) and a narrow, evidence-backed distinction within the assigned field. A useful source is a primary paper where a control changed the interpretation of a familiar observation. Pinpoint the result that supports the distinction. Readily searchable conclusions and questions whose answer is the name of an obscure finding make poor candidates. Use prior returns and first-attempt reasoning, when available, to identify approaches that solvers already handle. A rare term, recent publication or small literature cannot establish what a model saw in training.

For each candidate consider two questions privately. Carry the chosen inference into a complete item for independent authoring.

- **Would a generalist shortcut survive?** Try the strongest familiar explanation, quick lookup, visual cue or calculation suggested by the stem. Name the wrong conclusion it would produce, why it fits part of the evidence, and which specialist distinction overturns it. If stripping the niche names leaves an ordinary exercise with the same solution, choose another angle.
- **Would knowing the specialist fact give away the key?** Put every required specialist result into the givens or derive it there. Hide the references. Identify what they must still infer from the item's original evidence. Trace how interpreting one observation changes what another observation means, and which alternative the combination rules out. If the fact itself gives the answer, redesign. Change the decisive observation and check that the alternative can become correct. If two answers fit the original evidence, restore the premise or control that separates them. Extra arithmetic, longer prose and missing information do not supply this reasoning.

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
- Where is each biological premise given or derivable? Could an undergraduate obtain the answer by recognizing a term or running a small search?
- Name two explanations for the first observation. Which observation changes their predictions? Which plausible shortcut yields a different answer, and why would an expert reject it?
- Can you independently derive the key from the material a solver receives (the stem and any figure or answer choices)? For quantitative work, exhibit one feasible set of latent values and check mass balance, bounds and units. For a sharp bound, show attainability. For a diagnosis or classification, identify the observation separating the strongest alternative.
- Remove the decisive observation. Does the ambiguity return? Remove a decorative observation. Does the task still work? Keep clues that change the scientific inference.
- Which premises are established by peer-reviewed work? Which data are invented for the item? Check the paper and pinpoint the supporting figure, result or passage. Distinguish an inferred mechanism from direct experimental evidence.
- Draft the case from observation notes and replace shortcuts that would require an explanation to a colleague. Explain when and what was measured before interpreting it. The final field needs one question.
- Search public background concepts without sharing confidential material. Compare with authorized prior items for duplicate setups as well as wording. If an existing problem states the same deduction, choose a different inference.
- Use synthetic, nonidentifying clinical cases. Choose safe research questions, such as human physiology, measurement error, benign cell biology or diagnostic interpretation. Exclude CBRN/weaponization content.

### Separate reading from reasoning

Inspect the final rendered image at the size a solver sees. Make every decisive number, symbol, label, junction, arrowhead and direction large, typed and unambiguous. Use high contrast and clear units. Avoid handwriting, crowded or crossing lines to trace, miscount-prone arrays, and fine measurements or interpolation. Give decisive values or counts directly when reading them could change the answer.

Use two distinct checks on the design.

1. **Necessity.** Withhold the figure. If the remaining text determines the key, use text alone or redesign the exhibit.
2. **Reasoning.** Privately replace the figure with an accurate description of the raw observations, including every value, connection and direction. Omit interpretation. Identify what a specialist must still infer. If the task becomes routine, keep the observations clear and change the analysis. A figure can be indispensable and still fail this check.

In a permitted review, compare each attempt's first reading with the exhibit before judging its inference. Reversing a faint arrow is a reading error. Correctly describing the arrow and then drawing a conclusion that contradicts the stated rule can be a fair reasoning miss. One visual error warrants repair even when other attempts reasoned poorly. An absent explanation leaves the cause unknown.

### Check the hand solution and the strongest rival

Have the authorized verifier work from the final learner material. Write out a realistic pencil-and-paper route, including the largest intermediate values, exact symbolic manipulations and final digits. A short final fraction can hide pages of arithmetic. Simplify the inputs, expose a cancellation, or ask for a meaningful lower precision if a specialist would need software or unreasonable bookkeeping. Recheck that rounding preserves the distinction and the inference remains difficult. Avoid arbitrary digit caps.

Before testing, build the best case for a different answer. If attempts converge on a different result, reconstruct that route first. Identify the exact given that rules it out. If none exists, hold the item even when a minority found the intended key. State the deciding fact in the stem or exhibit, then rederive the answer and revisit the key, variants, grading and difficulty. A solution-only assumption cannot resolve ambiguity. A majority is a reason to investigate, never a substitute for evidence.

### Blinded first attempts

Freeze the learner-facing stem, figure, answer choices if any, grading key and accepted variants before a run. Identify the version by an archive or content hash. Set the number of attempts per condition before reading answers. For multiple choice shuffle the displayed options and keep the private key mapping separate. Give each fresh solver only the stem and permitted exhibit or choices. For image ablation, give a separate set of fresh solvers the identical text and choices with the image withheld. Keep answer-bearing captions, sources, filenames, hints and prior responses out of both inputs unless they are part of the actual learner-facing question.

Use only permitted checks. Record the frozen revision, allowed aids, proxy, conditions and stopping rule. Treat the local screen as a diagnostic. Two candidates with identical scores may differ completely in answerability. Do not select a favorable trio by repeating unchanged inputs. Preserve all versions and counts. After a substantive edit use fresh readers. Apply the [attempt review](review.md#interpret-attempts) before advancing.

For every attempt, compare the first answer with the frozen accepted forms. Then inspect the explanation for the decisive inference. Credit any scientifically valid route, including one missing from the worked solution. Record the first consequential error in a miss. For a match, check whether a wrong premise, cancellation of errors, rounding or guessing happened to produce the key. Mark a missing explanation as unverified. A shortcut that legitimately yields the answer still counts and may expose an easy question.

Report matches and justified matches over **all** attempts, including cutoffs, for each version and condition. For example, if one reader in three reaches the key by applying the wrong definition and the others miss, record 1/3 matches and 0/3 justified. Hold that item. Require a sound success and inspect every miss before interpreting the difficulty. Keep these diagnostics separate from the buyer’s grading policy.

If misses cluster around a paper-specific cutoff or convention, verify it in the primary source. Correct the omission, supply that fact and use fresh readers where permitted. If the problem becomes easy, keep the fact explicit and redesign the inference that follows it. Keep the biological judgment in how the stated facts apply. Check the key, ambiguities and missing givens before interpreting other misses. If the same shortcut persists across revisions, change the setup. Identify the local proxy and reserve portal counts and verdicts for observed portal results. For an actual Summit entry apply the [assignment-specific limits](summit-rules.md#afterquery-summit-only).

### Respond to the portal's evidence

This section covers an explicit Summit return only.

| Observed return | Author's next check |
|---|---|
| Too easy | Use any returned reasoning or counts to identify how the key was recoverable. If only the verdict is available, label the suspected shortcut as a hypothesis. Reapply both candidate comparisons before developing a replacement. Retire the inference if the same shortcut survives revisions. |
| Too hard or ambiguous | Recheck the key from the stem. Inspect apparent successes for accidental matches and shared misses for an unstated assumption. Test the smallest clarification separately. If it resolves the whole question, rebuild the reasoning step before retesting. |
| Output cutoff | Shorten bookkeeping, remove redundant states and simplify arithmetic while preserving the biological decision. |
| Key or rubric mismatch | Independently rederive from the frozen stem, reconcile the canonical key, variants, precision and final criterion, then recheck after typesetting. |
| Duplicate or searchable | Change the underlying scientific deduction and independently author new wording. Synonym substitution leaves the original task recognizable. |
| Figure misread | Check the first reported values, counts and directions. Redraw or state them explicitly. Repeat the transcript check and reassess the inference. |
| Excessive arithmetic | Check intermediate symbolic work as well as final precision. Simplify the calculation and recheck the alternatives. |
| Figure ablation | Check which required fact is available only in the figure. If the text alone suffices, use the text-only route or redesign the experiment. |

Use the actual portal outcome for the revision. [Record the result privately](review.md#record-and-revisit). Keep inferred causes distinct from observed rollouts. Never infer payment from approval.
