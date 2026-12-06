---
name: author-coding-challenges
description: Author and qualify repository-based tasks for training or evaluating coding agents. Use when the deliverable is a challenge with a reproducible start, a solver attempt and a defensible grading signal.
---

# Author a coding challenge

A useful score answers a specific question about the final work an agent produced. Start by naming a real caller, what they need to do, and the observation that would distinguish a correct change from a plausible incomplete one. For an existing challenge, enter at the first stage with missing evidence.

## Define a fair problem

Read the current assignment for allowed source, license, AI assistance, harness, attempts, grading method, budget, confidentiality and submission format. Record the applicable rules in a private [challenge record](references/challenge-record.md). Keep training-only exceptions scoped to their assignment. Obtain authorization separately for external actions.

Pin the starting source and runtime. Exercise the existing interface and run its relevant checks before choosing the problem. Record baseline failures and skips. For a from-scratch task, freeze the starter files and invocation instead. Prefer a fast reset and behavior that can be observed without a live third-party account.

Ask for an engineering outcome that requires understanding the repository. A realistic interaction between two existing behaviors often makes a better discriminator than a longer list of requirements. Write down one input where the straightforward implementation works and one where it breaks. For each graded requirement, identify its basis in the prompt or pinned repository. If two reasonable interpretations produce different scores, clarify the contract or accept both. Leave implementation choices open where the caller would accept either. For repeated submissions, compare the requested behavior, starting revision and failure mechanism with prior authorized work. A renamed prompt can still be the same task.

## Preserve the experiment

Freeze the prompt and base before the target attempt. Give the solver only the intended materials. Keep grader reasoning, private tests, reference patches, later fixes, prior attempts and credentials out of its accessible files, history and session. Give a verifier author the prompt and clean base independently of the target's edits. Follow the assigned model and tool restrictions. Record the actual model, harness, attempt settings and limits available to you.

Judge the final state. Replay the claimed miss through the public interface and record input, expected result, observed result and requirement. A build failure attributable to the patch can qualify. A corrected intermediate mistake does not. An outage or empty interrupted run gives no evidence about solution quality. A partial answer can be scored when the assignment permits it and concrete output supports the verdict. Keep successes and infrastructure errors in the attempt ledger. Changing the problem creates a new version and requires a fresh start. If the budget expires, give the observed outcome.

## Qualify the grader

Map requirements to observations in both directions. Look for untested promises and assertions that could reject a legitimate solution. Check adjacent allowed cases, preserved behavior and error paths. A rubric needs observable anchors and examples at the grading boundary. Count correlated defects once when the scoring contract treats them as one. Review model-generated tests as you would any other grader. Decide how partial credit works before reading target outcomes. Run the evaluator from a trusted copy so a solver edit to the tests cannot award itself credit.

Replay the same version of the grader on the relevant controls:

| Input | Evidence to look for |
|---|---|
| Clean start | Existing checks reproduce. A new or corrected behavior is measurably absent where the task requires a change. A behavior-preserving refactor may need a different discriminator. |
| Known-good result or independent oracle | The intended solution receives the expected score. Try a materially different valid implementation or equivalent output at the boundary most likely to be overspecified. |
| Plausible wrong result | A targeted omission fails for its expected reason while neighboring correct behavior still receives credit. A crash during test collection calls for diagnosis. |
| Frozen target attempt | Test identities, assertion observations and regression results support the reported score. Record skips, errors and denominators. |

Use controls appropriate to the contract and available evidence. A hidden reference solution may be unavailable. State which quality claim remains open and what evidence could settle it. When a test and the expected label disagree, revisit the requirement before changing either. An edit to the prompt or grader invalidates affected observations. A single miss supports a claim about that attempt. Claims about failure frequency require repeated comparable trials.

## Decide what can be submitted

Reconstruct the requested deliverable in a fresh directory or environment. Run its documented entry point, check that the intended cases actually executed, and inspect the final archive or patch for omitted fixtures, hidden answers, secrets and unrelated local files. Include only the artifacts the destination requests. Distinguish an artifact verified locally, a submission sent, and a result the platform accepted.

Report **ready**, **revise**, or **inconclusive** against the assignment's actual acceptance criteria. Hold a readiness claim if required evidence is missing, a known-good answer is penalized, or the observed failure depends on infrastructure or an unstated requirement. Preserve concrete evidence and the smallest next action. Keep private challenges out of public examples. For a batch, track attempts, qualified tasks, duplicates, rework and platform outcomes separately so a shrinking denominator cannot inflate the apparent success rate.
