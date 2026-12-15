# When finite cases cover every size

Start with the exact family, failure predicate and a well-founded size. Choose a cutoff b. Keep two obligations separate.

- **Finite claim.** Account for every legal object of size at most b, including the empty object when admitted. Recompute the original predicate or [prove the encoding and certificate bridge](../../lift-computational-certificates/SKILL.md). Check [coverage](../../verify-exhaustive-search/SKILL.md) before using an exclusion.
- **Reduction claim.** From *any* legal failure above b, produce a smaller legal failure with the same fixed parameters. If reducing a structure loses a condition, strengthen the induction statement and recheck the finite cases under that stronger statement. An alternative direct argument about all sizes may replace descent.

A least failure cannot be small by the first claim, or large by the second. Removing the second argument reopens the universal conclusion while preserving the finite evidence under unchanged definitions. A new counterexample to a proposed strengthening may leave the original goal true.

## Shortening a bad word

Run `python3 -IB scripts/cutoffs.py` from the skill directory. The [example](../scripts/cutoffs.py) asks whether any finite binary word starting at state 0 reaches state 3 in this machine.

| State | a | b |
|---|---|---|
| 0 | 1 | 0 |
| 1 | 2 | 0 |
| 2 | 0 | 1 |
| 3 | 3 | 3 |

The base calculation evaluates the empty word, two one-letter words and four two-letter words by following exactly one transition per letter. The Cartesian products cover all seven cases. None ends at 3.

For each of the eight three-letter prefixes p the checker finds whether the supplied shorter word q belongs to the base and ends at the same state. For example, baa and aa both end at 2. A word longer than two is p followed by a suffix s. By determinism, ps and qs end at the same state, by induction on s. Thus any failure of length at least three yields a strictly shorter failure, contradicting minimality. This proof uses the [word action](../../analyze-automata-and-words/SKILL.md) for this fixed machine.

The script checks the finite premises. The suffix argument above provides the mathematical induction. Withhold the substitution table and all eight prefix obligations reopen. A direct invariant, such as closure of {0,1,2} under both letters, could still provide a separate proof. Record any replacement route in the [computer science guide](../../engineering-mode/references/computer-science.md).
