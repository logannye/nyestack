---
name: explain-proofs
description: Explain why an existing mathematical proof works, locate the decisive inferences in a paper or Lean project, and distinguish what the method reveals from consequences of the theorem. Use for proof reading and conceptual interpretation.
---

# Explain an existing proof

Start with the phenomenon the reader wants to understand. Pin the edition, target, definitions, exceptional cases and verification status. Different proofs of the same theorem can explain it differently. Check the relevant source even when a survey supplies a beautiful story.

## Read in both directions

1. Start at the conclusion and unfold the final application. Translate each important predicate before paraphrasing its name. Record what the consumer needs, which premise supplies it and the exact line or equation that makes the connection. Follow the argument past wrappers and long chains of renaming.
2. Find the first surprising change of viewpoint. What was hard to measure or construct before it? Write the map, identity, inequality or choice of witness. Track what survives the change, what information is lost and how the proof gets enough back. In a quantitative argument follow the sign, the parameter order and the largest discarded term all the way through.
3. Reconstruct the argument forward. At a join, check that the branches refer to the same object, scale and hypotheses. Give a concrete near miss. Weaken the pivotal estimate, change the sign, remove a symmetry or interchange two quantifiers. Identify the first inference that would then fail. A limitation of this route leaves other proofs open.
4. Test the explanation on a small instance or a limiting case. Say which feature it illustrates and where the analogy ends. Tie the strongest intuition back to the precise step that licenses it. Include a competing reading if the evidence does not distinguish them.

For example, in a proof of Euclid's theorem the number one more than a product need only have a prime divisor outside the list. For the first six primes the new number is 30031, which equals 59 times 509. The remainder of one rules out each listed prime even when the constructed number is composite. That small failure identifies exactly what the construction preserves.

## Navigate Lean source

See [how to read a source map](references/locate.md) for an example with an unused import. From this directory run `python3 -IB scripts/locate.py --demo`. For a project with `src/Main.lean` run

```sh
python3 -IB scripts/locate.py /path/to/src --entry Main --find result --inventory
```

Use a single frozen source root. Repeat `--find` for simple final names. The report supplies file hashes, declaration candidates, mention lines and a shortest explicit import path from the entry. Compare the reachable files with those outside it. Inspect the actual proof bodies at both ends before describing any mathematical link. State how much was indexed, read and checked separately.

The locator is a lexical aid. It skips hidden paths and recognizes ordinary one-line imports and declaration starts. Notation, quoted names, strings with embedded syntax, macros, implicit arguments and generated declarations can hide or mimic references. Identical short names can denote different things. External or missing imports remain unresolved. An import or mention alone never establishes use, necessity, soundness or absence. For actual compiled dependencies use [dependency audit](../audit-proof-dependencies/SKILL.md). For a requested kernel check use [formal replay](../formalize-mathematics/SKILL.md).

## Explain what changed

Distinguish the statement, ideas specific to this argument, deductions available from the statement alone and your own interpretation. For each claimed consequence give the inference and its scope. An old equivalence can become unconditional when its premise is proved. Establish priority separately with [prior art](../map-prior-art/SKILL.md). A directory name, a striking analogy or an unfamiliar step cannot establish novelty.

Give the reader a short route through the primary sources. For each major insight say what difficulty it resolves, why the step suffices and what tempting stronger conclusion remains unsupported. A mathematical reviewer should be able to recover the reasoning from the cited passages and flag any unresolved transition. Revisit the reading on a change of edition, definitions or disputed premise. See the [mathematics guide](../engineering-mode/references/mathematics.md) for adjacent decisions.
