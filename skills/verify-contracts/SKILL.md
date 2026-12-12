---
name: verify-contracts
description: Use when a caller-visible guarantee requires explicit proof obligations, a formal check or a link from specification to implementation. Use maintain-proofs to check whether an existing proof survives a changed premise.
---

# Design and verify software contracts

Start with a promise someone relies on. State what that person could observe if it broke. Work backward to the obligations that establish the promise, then forward from the implementation to the evidence for each obligation.

## Choose the starting point

- **New behavior.** Write the caller-visible contract before choosing the representation or algorithm. Choose interfaces that make assumptions easy to establish and preserve. For example, a constructor can validate ordering once and return an immutable sorted sequence. When implementation is in scope, build and verify one complete path through the public entry point. For a design-only request, deliver the proposed contracts, open obligations, and how each would be checked.
- **Existing behavior.** Start with the named operation or failure. If the user leaves the target open, choose a consequential promise with weak existing evidence. Read the API, its callers, tests, and implementation. Distinguish intended behavior from incidental behavior. Trace through wrappers and error paths that can affect what callers see. In a verification-only task, preserve product behavior and report defects.
- **Changed behavior.** Retrieve the last checked revision, contract, and evidence. Inspect relevant changes to callers, implementations, dependencies, configuration, models, and proof tooling. Establish whether the promise changed deliberately, the verification has gone stale, or the code violates the promise. Use release or API requirements to resolve intent when the distinction matters.

## Challenge the specification

Write the contract in the caller's vocabulary. Define the accepted inputs, observable result or error, and permitted state changes. Account for progress or termination when callers depend on it. Include relevant environmental behavior such as retries, crashes, or concurrent writers. Translate the promise into a predicate or temporal property precise enough to check.

**Could every stated contract hold while the operation still gives a wrong answer?** Try a plausible wrong implementation. A sorter that always returns an empty sequence satisfies “the output is ordered.” A search over that sequence can be correct and still lose every input record. Sorting for this search must also preserve the input elements and their multiplicities.

Check that intended inputs satisfy the assumptions and that the cases the promise protects are reachable. Use a concrete witness for important cases or the verifier's satisfiability and reachability checks. An impossible precondition proves every postcondition vacuously. A plausible but overstrong precondition can silently exclude valid cases such as duplicates. Check the specification against an independent expression of intent, such as an API guarantee, a caller requirement, or an accepted example.

## Connect the obligations

When several owners or versions establish one result, use `compose-guarantees` to check that the local claims suffice together, including during rollout.

For each component assumption, identify who establishes it and when. A caller may prove a precondition, a boundary may validate it and reject invalid input, or the system may depend on an external guarantee. Show how the component guarantees imply the original promise. For a loop, identify what holds initially, what each iteration preserves, and why exit gives the result. If termination is promised, establish progress. For a protocol, identify actual atomic steps and the scheduling or delivery assumptions needed for progress.

Expose dependencies that could change the conclusion, such as a database isolation level, fixed-width arithmetic, or a trusted library contract. Choose the smallest faithful scope. Keep uncovered paths and unproved obligations visible.

## Match the check to the claim

Prefer a supported tool the project can rerun. Record both **what was checked** (source, executable, extracted model, or separate model) and **how** (proof, exhaustive search within bounds, or testing). The two choices are independent.

| Evidence | What to establish and report |
|---|---|
| Machine-checked proof | State the theorem, the artifact it describes, and the assumptions. Identify trusted axioms and external specifications. Treat a conclusion that depends on an admitted lemma as conditional on that lemma. A source proof covers the stated language semantics and configurations. |
| Exhaustive bounded check | Give input or state bounds, environmental choices, and whether exploration completed. Explain what larger inputs or additional schedules could introduce. |
| Separate model | Map its states, transitions, and atomicity to the implementation. State whether correspondence is proved by refinement, checked by conformance tests, or justified by review. Report the model result and the evidence for correspondence separately. |
| Generated or example tests | Exercise the real entry point against an independent oracle or invariant. Record the cases, bounds or seed as applicable. A passing sample supplies test evidence. A reproducible violating input can refute the contract. |

When the project uses Lean, follow [checking a Lean contract](references/lean-contract.md) for theorem selection, transitive axiom inspection and the link to production code. The worked example includes an independently checkable boundary failure. For an acceptance decision, name the theorem and its checked definitions, pin the toolchain, compare reported axioms with the approved set, and reject proof placeholders. Follow a shipped caller to the checked computation, including numeric representations and translations. A port into another language needs its own correspondence evidence. If only sample comparisons link the two, report the tested inputs and keep a general equivalence claim open.

If the requested strength is unavailable, run the strongest useful authorized check and leave the stronger claim open. A timeout, incomplete search, or undischarged proof obligation is inconclusive. When a checker reports a violation, determine whether the trace or input is feasible in the real system. Preserve a genuine counterexample. If the abstraction admitted an impossible behavior, justify its correction from the code and rerun.

## Demonstrate that the check detects a relevant break

Run the baseline. On an isolated copy, introduce a small change that violates the chosen property on an allowed input or execution. Confirm **which step detects which break**. For a source verifier, change the implementation. For a standalone model, change a modeled transition to exercise the property. If the workflow claims to detect source drift, independently change the source and exercise the stated correspondence check. An unchanged standalone model has no way to observe that source edit.

Discard the scratch edit and confirm the baseline outcome. If the baseline already violates the contract, a replayable real counterexample can demonstrate detection directly. An unsuccessful proof attempt alone leaves the question open. Keep the original contract and record the finding. A detected mutation shows sensitivity to that particular break.

## Leave evidence that survives a change

Use the project's existing verification and CI conventions. Record the contract, covered entry points and dependencies, checked revision and configuration, tool version, one reproducible command, outcome, bounds, trusted assumptions, and remaining obligations. Keep the evidence kind alongside the outcome. For a design with no implementation, mark obligations as proposed.

When implementing a repeatable workflow, wire the affected checks into the project's authorized CI or validation entry point. Recheck dependents when interfaces, assumptions, or proof inputs change. Surface weakened guarantees, strengthened preconditions, narrower bounds, and new trusted assumptions for review. Require evidence that the expected obligations actually ran and passed before marking a proof gate successful. Advance the recorded revision after confirming that the check still describes that revision.

If asked to generate a project-local verification skill, include discoverable frontmatter, actual covered paths and commands, and instructions for interpreting failures and refreshing the evidence. Run that workflow once from its documented entry point. In the handoff, say what the caller can rely on, for which revision and assumptions, what remains open, and how to rerun the check.

This workflow builds on [Cursor's formal verification skill](https://github.com/cursor/plugins/blob/main/pstack/skills/create-formal-verification-skill/SKILL.md).

For machine arithmetic and decision thresholds use `verify-numerics`. For a release, require a separate implementation check covering the actual entry point and build. A [signed implementation observation](../compose-guarantees/references/systems.md) records its strength and links to the named proof.
