# A rational tick with simultaneous ports

Use the [science command](../../engineering-mode/references/science.md). Freeze exactly `system` and `claim` in the problem. The separate [request](../examples/evidence.json) must contain only `{"recompute":true}`. The [checker](../scripts/check.py) reconstructs one tick from the supplied rational data.

## Read the rows

Use integer `version` 1 and `kind` set to `"linear"`. Use integers or fraction strings for the numeric data. Fix a common unit for all counted stocks. Express every external rate as a signed amount per tick or encode its conversion in the corresponding coefficients.

| Field | One tick |
|---|---|
| `inputs` | Up to 16 fixed external values u. Include a fixed 1 as an input for affine terms. |
| `stocks` | Up to 16 ordinary stock values x at the beginning of the tick. |
| `delays` | Up to 16 stored amounts d. Each entry has a current `value` and an integer `signal` source indexed from zero. |
| `signals` | One row per simultaneous output y, from 1 to 16 rows. |
| `next` | One row for each ordinary stock, giving its next value. |
| `boundary` | One coefficient per external input. Their dot product with u gives the declared net addition to the system. |

Every signal and next-stock row gives coefficients in the order **u, x, d, y**. Include all zero coefficients. Only y is unknown. Each delay reads its old amount and stores its named output y after the tick. Include a delayed transfer in d alone until accepted at the receiving stock. Every delay slot counts toward the total, even if two slots take the same signal. The balance convention fits material or work in transit. A copied measurement with no conserved amount needs a different accounting model.

For the [example](../examples/problem.json) the columns are admissions, service, backlog, old transit and current output. The output equals admissions. The next backlog equals backlog plus old transit minus service. New transit equals output. This check takes service as given. The caller must justify nonnegativity, capacity limits, rejected work and which service branch applies.

## State the question

Require `solution` equal to `"unique"`, `"inconsistent"` or `"underdetermined"`. For a unique assignment, optionally predict the Boolean `conserved` and any of the complete vectors `signals`, `next` and `delays`. Here `delays` means the **new values** in slot order. Use only `solution` to claim inconsistency or underdetermination.

The report gives the actual classification and coefficient rank. A mismatch refutes the claim. Inspect the returned fields even on success. A verified claim of inconsistency identifies an unusable interconnection. If the claim asks only for uniqueness, a balance error remains possible.

## Reconstruct the evidence

Write z for the concatenation of u, x and d. Split the signal rows into B and D, so y = Bz + Dy. Perform exact row reduction on the augmented matrix [I − D | Bz | I]. The last block records how to combine the original equations. Row swaps, division by a nonzero pivot and row addition preserve the solutions over the rationals.

- **Inconsistent.** The reported `combination` annihilates every signal coefficient but produces a nonzero `contradiction` on the right. No assignment solves the equations for this z.
- **Underdetermined.** The `particular` assignment solves the equations. Adding the nonzero `direction` gives another solution because the direction solves the homogeneous equations. Determining whether a particular downstream observable remains unique requires a further check.
- **Unique.** Substitute the single assignment into the stock updates and sample the named signals into the delay slots. Sum ordinary and delayed amounts for `before` and `after`. The checker returns `residual` equal to after minus before minus the declared `net`. Only exact zero yields `conserved` true.

For example, y = u + y is inconsistent at u = 1 and underdetermined at u = 0. Replacing the rightmost y with a stored d gives y = u + d and d′ = y. The added state has to be initialized. This replacement changes the dynamics and can hide a wiring mistake.

For n signals, m ordinary stocks and w columns, evaluation uses O(n³ + (n + m)w) rational operations and O(n² + (n + m)w) storage. A computed dot product, normalized or eliminated entry, total or residual whose reduced numerator or denominator exceeds 1,024 bits leaves the result `unresolved`. For a control use one unit input and eleven signals in a chain, each multiplying its predecessor by 10³⁰, starting with the input. Ten such multiplications fit the limit. Larger exact problems need a separately justified arithmetic budget. Never round away the discrepancy.

One successful balance covers the specified values and tick. A law for all inputs needs a symbolic identity or other general proof. For signed or constrained dynamics also establish physical admissibility before transferring conclusions.
