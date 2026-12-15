---
name: discover-conjectures
description: Generate candidate identities, invariants, inequalities or structural rules from examples. Use for automated conjecture search, separating rival patterns and finding counterexamples before attempting proof.
---

# Find a statement worth proving

Write down the objects, legal transformations and question. Which variables can a proposed formula depend on? Record the exact evaluator and its failure cases. Check it against an independent construction on simple objects. A shared bug in a generator and its oracle can look like a new law.

Pass candidate identities to `perform-symbolic-computation` with the original coefficient domain. Use `verify-exhaustive-search` when a finite exclusion depends on checking every branch.

## Search for competing explanations

1. Choose a small language suited to the question. Try low-degree relations for exact sequences, conserved quantities for updates or implications between graph properties. Specify coefficient, degree, size and time limits. Include simple rivals such as constants, periodic artifacts and known laws. Record the order, stopping rule and all attempts, including empty searches.
2. Canonicalize equivalent objects only after checking the proposed symmetry. Keep the original witness and its mapping. Count distinct families alongside raw support. Reject premises that never fire and features derived from the answer. Check fitted identities in exact arithmetic or bound the residual. Interpolation can match any finite prefix.
3. Keep the simplest distinct candidates and the cases that justify each term. Preserve alternatives that agree on observed data. Express each as a quantified statement, with its domain and exceptions. Freeze the candidates, code and development inputs before opening separate evidence.
4. Construct a legal example where the predictions differ. Try a new family, a boundary, a larger size and a broken symmetry. Test an implication where its premise holds. A case where it never fires leaves it untested. Recompute a failure independently and shrink it while preserving every premise. Record the original and reduced witness. A revised conjecture starts a new search with the exposed cases marked as development data.

Hand the strongest surviving statement to `develop-mathematical-theory`. Look for a recurrence, decomposition or finite reduction that explains why it must hold. Prove the reduction as well as checking the reduced cases. Use `verify-contracts` for machine checking, `map-prior-art` before claiming novelty and `audit-data-exposure` when independence matters.

## A small executable search

Use the [offline search and proof example](references/search.md) for Boolean properties. From this skill directory run

```sh
python3 -IB scripts/discover.py mine examples/development.json
python3 -IB scripts/discover.py challenge examples/development.json examples/challenge.json
```

Both “ends in 7” and “odd and indivisible by 3” predict a square congruent to 1 modulo 24 on the first table. Test 27 to isolate the shortcut. Its square leaves remainder 9. The second pattern suggests a stronger question. Is it also necessary? The [Lean proof](references/Square.lean) answers both directions for every natural number.

Return the search space and coverage, frozen candidates, supporting examples, refutations, untested regions and the next proof obligation. Label finite evidence explicitly even when all probes agree.

For an established target, try the auxiliary lemma and reduction methods in the [mathematics guide](../engineering-mode/references/mathematics.md).
