# One transition with recorded ancestry

Freeze both censuses, the event log, measurement definition and claim before checking. Keep the controller's problem digest with the report. The [checker](../scripts/check.py) verifies the accounting conditional on those observations. It cannot authenticate a parent assignment or recover an omitted member.

## Replay contract

The [problem](../examples/problem.json) has exactly `system` and `claim`. The [evidence](../examples/evidence.json) is exactly `{"recompute":true}`. Use these five system fields.

- `version` is the integer 1 and `kind` is `"ancestry"`.
- `before` and `after` each list 1 to 256 equally weighted trait values in census order. Their lengths may differ. Keep repeated values.
- `parents[j]` gives the zero-based integer index in `before` of the sole parent of `after[j]`. Supply one entry per descendant. Use `null` for an unknown link. An unchanged survivor also needs an entry. Multi-parent inheritance and immigration require a separate accounting model.

The claim gives exactly `between` and `within` in trait units. For traits and claims use integers or strings of the form `"-2/3"` or `"4"`. Each part has at most 32 decimal digits. Denominators are positive with no leading zero. All comparisons use exact rationals.

## Reconstruct the change

Write z for the original n values, y for the new m values and p for parent indices. Count each occurrence of i in p as one contribution to wᵢ. Then Σwᵢ = m. With A the original mean and B the new mean, the mean trait after copying alone is P = Σwᵢzᵢ / m.

- `between` = P − A = Σ(wᵢ − m/n)(zᵢ − A) / m. Expanding the product cancels the centered sum and gives the population covariance of contribution and trait divided by mean contribution.
- `within` = Σ(yⱼ − `z[p[j]]`) / m = B − P. Grouping the parent terms by index gives exactly Σwᵢzᵢ. Each descendant has equal weight even if one parent has many copies.
- `change` = B − A. Adding the two terms cancels P. No step divides by wᵢ, so extinct members still count in A.

The [integer identity](Attribution.lean) uses one row per descendant paired with its assigned parent. To connect the rational calculation to `Attribution.price`, multiply every trait by a common positive denominator D. Use the scaled original population as the source and the scaled pairs in parent-first order as rows. Divide the identity by Dnm to recover the two mean differences. The algebra assumes the supplied rows. The index checks and Python implementation require separate tests.

The checker tallies contributions in one pass, then computes both terms and independently checks their sum. This costs O(n + m) exact arithmetic operations and O(n + m) stored entries. Integer widths depend on denominators. If a reported mean or difference needs over 1024 bits in either reduced part, the result is `unresolved`. Unknown links also give `unresolved` and preserve the endpoint means and their difference when all three fit. Malformed records fail validation.

A complete replay reports `before_mean`, `parent_mean`, `after_mean` and the three differences as reduced rational strings. The `counts` array follows original order. `extinct` lists original indices with zero descendants at this census and `changed` lists descendant indices differing from their parent. Only a match on both terms returns `verified`. A `refuted` claim includes `mismatches`.

## A neutral control with drift

Start with [6, 4]. Each of two slots copies a uniformly chosen parent independently, without edits. The four ordered draws [0, 0], [0, 1], [1, 0] and [1, 1] give representation shifts +1, 0, 0 and −1 with equal probability. Within-lineage change is always zero. The expectation is zero even though half the draws lose one lineage. Hence a realized shift of −1 alone is compatible with neutral drift.

For an empirical selection study fix the neutral rule, test statistic, number of independent populations and decision threshold before the runs. Respect joint sampling constraints in the null. Descendants in one run may share ancestors, opponents and random events. Use [statistical error control](../../control-statistical-error/SKILL.md) across repeated looks or traits.
