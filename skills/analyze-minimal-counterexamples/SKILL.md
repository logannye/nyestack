---
name: analyze-minimal-counterexamples
description: Analyze a least obstruction in a proof by contradiction or induction. Check well-founded descent, class preservation, reducible configurations and extension of solutions to the original object. Check cutoff arguments that extend finite evidence to all sizes.
---

# Find what a smallest counterexample must avoid

Write the exact theorem and its negation. A smallest failure of a proposed proof step may still satisfy the theorem. Keep the assertion being attacked visible beside each witness.

For a claim beyond a verified range, follow the [cutoff and induction example](references/cutoffs.md). Test separately whether the finite cases hold and whether every larger failure yields a smaller one.

1. **Order the candidates.** Choose a well-founded measure such as a lexicographic tuple of natural numbers. Show a counterexample would give a minimal one. State which parameters stay fixed and check the base cases, including empty and disconnected objects where admitted.
2. **Make one reduction explicit.** Identify the local configuration, boundary data and permitted operation. Show the reduced object is smaller, still lies in the class and satisfies every premise needed for minimality. For instance, deleting an internal vertex of a tree may disconnect it. If the argument invokes a stronger statement, prove that statement by its own induction.
3. **Lift the conclusion.** Minimality often supplies some solution on the smaller object. To use that fact, extend every possible supplied solution or prove existence of a compatible one. Record any relabeling or repair and verify constraints both inside and across the boundary. Look for two reduced solutions with different extension behavior.
4. **Prove coverage.** List what minimality now forbids. Prove these exclusions impossible together, for example by a degree sum or a discharging argument with conserved total charge. Check configurations where several rules overlap. A finite catalog still needs an unavoidability argument.

Return the measure, reduction, preserved hypotheses, lift and remaining configurations. When splitting cases, pin the same boundary convention and use separate records for unavoidability and each extension lemma. Send a failed lift to [synthesize-auxiliary-lemmas](../synthesize-auxiliary-lemmas/SKILL.md). See the [mathematics guide](../engineering-mode/references/mathematics.md) for integrating the repaired argument.

## Extending a graceful path

A graceful labeling of a tree with m edges uses labels 0 through m once each and all absolute edge differences 1 through m once each. Run [the example](scripts/example.py) here with `python3 -IB scripts/example.py`.

The path 0–2–1 is graceful. Appending 3 repeats difference 2. The larger path still admits 0–3–1–2. In fact, keeping the old labels and attaching m+1 works exactly when the attachment label is zero, since the only missing difference is m+1. The example checks that criterion on all graceful labelings of paths with two through six vertices at the right endpoint. It leaves open whether one can arrange a suitable attachment label in general trees.
