---
name: analyze-automata-and-words
description: Prove synchronization, separation, recognition or factorization bounds using the action of words on automata. Track exactly which states share a witness and what it costs.
---

# Find the action that determines the word bound

Fix the alphabet, reading order, empty word, transition type, start and accepting states where applicable. Identify the independent parameters, such as word length, states and codeword length. State which objects are chosen before the word. A single automaton for a whole language has a different burden from a separator chosen for two given strings.

1. **Build the action.** For a total deterministic machine, put δ(S,a) = {δ(q,a) for q in S}. Extend by reading left to right. Check δ(S,uv) = δ(δ(S,u),v). Preserve missing transitions explicitly if partiality matters. With nondeterminism specify which runs must succeed and when empty moves are allowed.
2. **Choose the witness.** A reset sends the entire state set to a singleton. Pair merging starts with just two states. For separation, run both words from the same start and require exactly one accepting endpoint. To lower-bound state count, prove that distinguishable prefixes must stay separate using a suffix that changes acceptance. For factorization, track possible cut positions and unfinished factors. Membership in a concatenation, occurrence inside one and uniqueness of parsing have different tests.
3. **Charge the construction.** On a finite subset graph breadth-first search finds a shortest reset. A repeated subset has identical continuations, so a shortest path never needs a loop. Count the states actually represented, including any auxiliary memory. Charge concatenated words by their full lengths. For a syntactic monoid check both left and right contexts before merging words.
4. **Extend with care.** To cover all sizes, give a family construction or induction with the same alphabet and operation set. Use [extremal bounds](../prove-extremal-bounds/SKILL.md) for matching obstructions or [decidability](../prove-decidability-reductions/SKILL.md) for termination on every input. Return the transition table or law, quantifiers, witness or obstruction, cost and covered domain to the [computer science guide](../engineering-mode/references/computer-science.md).

## A word for each pair and a word for everyone

Run the [example](scripts/example.py) here with `python3 -IB scripts/example.py`. Letter a cycles 0,1,2. Letter b sends 2 to 0 and fixes 0 and 1. The shortest pair words for 01, 02 and 12 are aab, b and ab. No word of length at most three synchronizes all three states. The word baab succeeds.

Replay [ResetRoutes.lean](references/ResetRoutes.lean) with Lean 4.29.1 using `lean -DwarningAsError=true references/ResetRoutes.lean`. This core-only example uses the same table and checks two routes toward a common word.

- `Synchronization.composePairs` merges the current images of a distinguished state and each additional listed state, spending at most d letters per entry. Determinism preserves earlier merges. With each other state listed once the bound is (n − 1)d. `Three.exampleResult` and `Three.threeStates` show why setting d = n − 1 fails here even though four letters suffice.
- `Synchronization.fromPotential` requires a natural potential initially within budget. Every prefix that fails to reset must admit a nonempty continuation whose length is paid by the decrease. Constructing such a potential within (n − 1)² for every synchronizing machine remains a separate obligation.

The pair composition uses propext and Quot.sound. The two example results use propext. The potential implication also uses Classical.choice and Quot.sound. The proofs concern the stated transition action. The general quadratic bound and the Python implementation remain outside their conclusions.
