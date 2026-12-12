---
name: test-contract
description: Write or review a behavioral test for a caller-visible contract. Use when a regression check may mirror the implementation, miss a broken effect, or fail after a harmless internal refactor.
---

# Test the observable contract

State what a caller can observe through the supported interface and why that observation matters. Look for return values, machine-readable errors, independently retrieved state, or effects an external recipient actually sees. Derive the expected result from a requirement, accepted example, or independently implemented oracle. Identify its assumptions. Avoid generating expected values by calling the production helper being tested.

Choose an input that distinguishes the intended behavior from a plausible mistake. Pair a prohibited result with a nearby legitimate result when a blanket refusal could pass the test. Check sandboxed external effects at the receiving boundary when the contract promises delivery.

For a critical regression check, exercise two controls when feasible:

- Introduce a representative behavior change in an isolated copy. Run the test and confirm it fails for the expected observation. A broken fixture or syntax error provides little information about the assertion.
- Run the same test against a behavior-preserving implementation or a known refactor under the same contract. A failure here may expose accidental coupling to internal structure.

Return to the original implementation and reproduce the baseline. Report the expectation's origin, the tested cases, the actual control outcomes, and any control you only reasoned about.

For duplicate notifications, use a test recipient that records delivered messages. A deliberate double delivery should make the count assertion fail. Reordering private dispatcher methods while still delivering once should preserve the result.

## Check whole families of cases

Generate from the legal input domain, retaining the seed and replay input. Compare against a simpler independent oracle or an invariant under a transformation such as permuting partitions. Shrink a failure while preserving that domain and the same observed discrepancy. Keep it as a regression case.

Perturb one relevant behavior on an isolated copy, identify the precise failed assertion, then exercise a valid alternative and restore the baseline. Keep survivors visible. See [control observations](../compose-guarantees/references/systems.md) for checking that the complete set ran.
