# A negative result with a favorable mean

This worked abstract uses the synthetic [protocol](../../audit-paper-claims/examples/transfer.md), [study](../../audit-paper-claims/examples/transfer.json) and [paired observations](../../audit-paper-claims/examples/losses.json). The draft has no independent review.

## Lower mean loss accompanied by a regression in one task family

We tested whether a revision could reduce mean normalized squared error by at least 5% without increasing error in either task family. Across four equally weighted cases, mean error fell from 1.00 to 0.95. Error fell to 0.90 on each of three cases in family A and rose from 1.00 to 1.10 on the only case in family B. The revision therefore missed the combined criterion. Prior exposure to family A and incomplete access records limit this comparison to diagnosis. A single case leaves the frequency of regressions in family B unknown.

## Evidence accompanying the draft

| Family | Cases | Reference mean | Revision mean | Revision minus reference |
|---|---:|---:|---:|---:|
| A | 3 | 1.00 | 0.90 | −0.10 |
| B | 1 | 1.00 | 1.10 | +0.10 |
| All | 4 | 1.00 | 0.95 | −0.05 |

**Table 1.** Mean normalized squared error over the four paired cases. Lower is better. Values describe the observed cases only.

Rebuild Table 1 from the two completed attempts in the linked observations. Join cases by ID and obtain family labels from the study. Average each arm within family. For the primary mean use (3 × 0.90 + 1.10)/4 = 0.95. The relative reduction is (1.00 − 0.95)/1.00 = 5%. Giving each family equal weight would yield 1.00 for both arms. Keep that sensitivity check separate from the planned comparison.

Map the headline, sentences 2–3 and Table 1 to study claim `table`, and sentence 4 to `decision`, which depends on `table`. Sentence 1 specifies the protocol. Sentences 5–6 need the exposure record and roster. Register the scope limitation separately before relying on complete claim coverage. Pin the [reviewed evidence](../../audit-paper-claims/references/records.md) when available.

Try shortening the heading to “Revision meets improvement target.” A reader could infer that both conditions passed. Preserve the family regression even under a tight word limit.
