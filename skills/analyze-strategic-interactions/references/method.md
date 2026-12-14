# Exact deviations in a finite normal form game

## Freeze the tables

The [checker](../scripts/check.py) takes a [problem](../examples/problem.json) containing only `system` and `claim`. The only [evidence](../examples/evidence.json) is `{"recompute":true}`. Preserve the original table order and the mapping from action IDs to real choices. Review them independently before pinning the problem digest.

The system has exactly five fields.

- `version` is integer 1 and `kind` is `"game"`.
- `actions` gives one count per player, in player order. Supply 2–8 players with 1–64 actions each. A count m permits exactly the integers 0 through m−1. A count of one locks that player. Every combination must be feasible. For coupled constraints or state-dependent menus, establish a valid game representation first.
- `payoffs` contains one row of private utilities per profile, one value per player in player order. Higher is better. Use lexicographic order with the last player varying fastest. For counts `[2,3]` the rows correspond to 00, 01, 02, 10, 11 and 12.
- `welfare` gives a single social score per profile in that same order. Higher is better. Choose the metric and distributional weights in advance. Only private utilities enter the incentive calculation.

Use integers or strings such as `"-2/3"` for utilities and welfare. The [runner](../../engineering-mode/scripts/science.py) accepts at most 32 digits per integer part, numerator or denominator. Denominators must be positive with no leading zeros. Decimal literals, nonfinite numbers and booleans are invalid as quantities. Exact rational arithmetic keeps ties exact and emits reduced strings such as `"0"` or `"3/2"`.

The claim has exactly `profile` (one legal action ID per player), `equilibrium` and `optimal` (both booleans). A verified result means **both flags match**. A verified claim with `equilibrium` false establishes a profitable deviation. A mismatch refutes the submitted conjunction. Inspect the two computed flags separately.

Malformed inputs, files above 2 MiB each and games above 8192 profiles produce input errors. A well-formed game with 4097–8192 profiles exceeds the checker's storage budget and returns `unresolved`. Preserve the whole game if replaying with more resources. Deleting actions can create equilibria.

## Inspect the result

For player i at profile a, compute the largest of zero and every difference

```text
u_i(a with component i replaced by b) − u_i(a), for b distinct from a_i.
```

The vector `gains` reports those maxima in player order. Its maximum `gain` is zero exactly when `equilibrium` holds. A tie with staying is allowed. A positive maximum yields a `witness` with zero-based `player`, replacement `action`, and that player's `before` and `after` utilities. Ties for largest positive gain choose the lowest player index then lowest action. Otherwise the witness is null. Rescaling one player's utilities by a positive factor can change the witness ranking while leaving equilibrium unchanged.

The original score is `welfare`. The `social_optimum` gives the lexicographically first maximizing `profile` and its `welfare`. Any tied maximum satisfies `optimal`. Subtract the original score from the maximum for the welfare gap. A single profile cannot establish a worst-case loss over all equilibria.

For n players with counts mᵢ, `profiles` is P = ∏ mᵢ and `deviations` is D = ∑ (mᵢ − 1). Each Cartesian tuple occurs once. Changing exactly one coordinate to a distinct value identifies a unique player and replacement. Thus the D comparisons cover all permitted unilateral changes with no duplicates. The welfare scan covers every profile including the submitted one. Storing the table uses O(nP) space. With bounded rational inputs the full scan costs O(nP) and tuple construction and lookup take O(nD) expected time under ordinary dictionary hashing.

## Try to reverse the conclusion

- Replace the example payoffs with `[[5,5],[0,0],[0,0],[1,1]]`. Both matching profiles are equilibria. Each player now prefers to match the other. The same welfare gap survives even though the incentive for individual defection from batching disappears.
- Change only the welfare table. The individual gains and witness must stay fixed. If the social metric was itself disclosed or rewarded, model any change in information or private utility separately.
- If every private payoff may be wrong by at most e, a difference can shift by at most 2e by the triangle inequality. A gain above 2e remains profitable. For a robust equilibrium, bound every alternative's signed difference from above before clamping. A reported zero alone conceals ties.

The replay checks one pure profile in the supplied game. Mixed profiles, coalitions, private information, contingent plans and behavior over time need their own models and evidence. Validate any mapping from observations to the game separately.
