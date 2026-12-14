# Boolean clause certificates

The controller supplies exactly `variables` (0–128), `clauses` (0–2048 lists of at most 256 literals) and `claim` (`"sat"` or `"unsat"`). A literal is a one-based integer variable index, negated for logical NOT. Each clause is a disjunction. All clauses must hold. An empty clause is false and an empty collection is true. Keep original clause order, including duplicates, for proof references. Zero is never a literal.

Supply one evidence object with exactly one of these keys.

| Key | Required value |
|---|---|
| `assignment` | One integer 0 or 1 per variable in order. The checker requires every clause to contain a true literal. |
| `resolution` | Up to 4096 steps of the form `[left, right, pivot]`. The first two entries are one-based clause IDs. A signed pivot must occur in the left clause and its negation in the right. |
| `search` | `true` requests local certificate generation for at most 10 variables and 256 clauses. Save `details.certificate` as the evidence object for direct replay. |

A resolution step appends one clause after all existing IDs. Remove the pivot from the left clause and its negation from the right, then take the union. No other complementary pair can be dropped. For example, resolving `[1,2]` with `[-1,-2]` on 1 yields the tautology `[2,-2]`. Dropping both pairs would falsely refute a satisfiable formula.

Any assignment satisfying both parents must satisfy that union, since one of the two pivot literals is false. By induction every derived clause follows from the input. An empty clause, supplied or derived, rules out all models. In the triangle, clauses 7 and 8 derive the unit 1, clauses 9 and 10 derive its negation, and clause 11 is empty.

The [checker](../scripts/check.py) can also search the binary tree of assignments. At a failing leaf, return the ID of a false original clause. At a failed split, either a returned clause already excludes the entire prefix or its two children supply opposite pivot literals and a resolution step excludes the prefix. The search emits at most 2ⁿ − 1 steps. It rechecks the resulting model or derivation before deciding. Explicit replay uses work proportional to the input plus the combined parent widths for the steps.

A checked answer that agrees with the claim yields `verified`. The opposite answer yields `refuted`. A wrong model, unsupported search size or incomplete proof yields `unresolved`. Ill-formed inputs, including forward references, fail validation. Keep the report with the problem and evidence bytes, and use `--expect` with the controller's saved problem SHA-256. A valid Boolean proof still requires the original encoding argument. This format covers binary resolution only.
