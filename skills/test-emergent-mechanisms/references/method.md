# A matched test of binary coordination

One trial consists of one pair of binary actions A and B. The outcome is 1 when they agree, including joint inactivity. The score is its probability over trials.

## Frozen inputs

The [problem](../examples/problem.json) contains exactly `system` and `claim`. The system has five fields.

| Field | Value |
|---|---|
| `version` | Integer 1 |
| `kind` | `coordination` |
| `activity` | Probability p that each private drive is 1 |
| `coupling` | Probability q that the switch is on |
| `threshold` | Minimum agreement t that counts as a pattern |

Use probabilities from 0 through 1. Supply integers or exact strings such as `"3/4"` with at most 32 digits per part and a positive denominator without leading zeros. Decimals and booleans are invalid probabilities.

Claim three booleans. Set `pattern` if intact agreement reaches t, `necessary` if intact agreement reaches t and the cut falls strictly below t, and `separates` if the two flip scores differ. The [evidence](../examples/evidence.json) contains only `"recompute": true` unless testing the optional observation below.

## What changes in each run?

Draw X and Y independently with probability p of 1. Draw C independently with probability q of 1. Use the same triple in each row. When C is zero, B always takes Y.

| Score key | A | B when C is one |
|---|---|---|
| `agreement` | X | A |
| `cut` | X | Y |
| `restored` | X | A |
| `rival` | X | X |
| `flip` | 1 − X | A |
| `rival_flip` | 1 − X | X |

The [checker](../scripts/check.py) accumulates the product probability of each of the eight triples into four joint cells for each row. It uses exact fractions throughout. The six scores are the sums of the two diagonal cells. Under each score key, `joint` gives the probabilities of 00, 01, 10 and 11 in that order, and `marginals` gives the probabilities that A and B are active. All probability outputs are reduced strings. The cut keeps both activity rates at p, even when it changes agreement. Restoration runs the original rule again on the same inputs. A system with memory would need a separate test for recovery after a disruption.

For an independent calculation, let d = p² + (1 − p)². The cut scores d. The intact, restored and rival scores all equal q + (1 − q)d. In fact the rival gives exactly the same actions on every intact triple because A equals X. The flip replaces the action while leaving X fixed. Agreement under the rival becomes (1 − q)(1 − d). Copying adds q to that probability. Their difference, `flip_contrast`, vanishes when q is zero. At p equal to 0 or 1 the cut already gives perfect agreement, even if the flip separates the rules.

## Compare an independently known flip probability

Optionally add `flip_match` to the claim and `observed_flip` to the evidence together. Supply the exact agreement probability under the same flip, or null when unavailable. The observed fraction can use up to 96 digits per part so either prediction can be replayed. Its reduced denominator divides the product of the two drive denominators and the switch denominator. Claim `interaction` or `rival` for a unique match, `both` for a match to both predictions or `neither` if both miss. For example, `"11/16"` matches only `interaction` in the example. A known mismatch refutes the conjunction. Otherwise a missing observation leaves this extra claim unresolved. With all requested comparisons satisfied, the result is verified.

This is an equality test against two frozen predictions. A sample proportion carries sampling error and cannot serve as a known probability. To interpret a real experiment, define the population and intervention, check whether the private signal stayed fixed, account for spillovers and measurement error, and quantify uncertainty. Other mechanisms may also match. The checker cannot establish the observation's provenance or identify the actual cause.
