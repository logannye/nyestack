---
name: invent-computational-methods
description: Invent candidate learning rules, representations, algorithms or numerical methods around a specific limitation. Derive a minimal mechanism and predict when a simpler rival should beat it.
---

# Turn a limitation into a mechanism

State the outcome to preserve, the information available when the choice is made and the cost that makes the obvious solution unattractive. Write down a simple correct reference. If the aim itself is unclear, use `frame-research-questions`.

## Change the smallest consequential assumption

Find two inputs the current representation confuses, a symmetry the update destroys or a repeated calculation that discards useful structure. Explain exactly where the loss occurs. An impossibility under fixed assumptions points to what a method must change.

Generate alternatives that spend different resources. One might retain an extra statistic, another recover information on demand. For a learner, try changing what it observes, the supervision or the update before adding capacity. Include a fixed rule when one could suffice. Borrowing a technique from another field requires identifying what property survives translation.

Give each viable idea an equation or executable sketch, initialization, update, readout and failure behavior. Account for any training, preprocessing, communication or fallback it introduces. Name the regime where the mechanism should help and where its costs or assumptions should defeat it. Remove or replace its distinctive part and predict how the answer changes.

## Did the running total ever cross the limit?

A recorder splits signed integer changes into ordered blocks. From zero, (+3, −3) reaches 3 and (−3, +3) never does. Both blocks sum to zero. A learner seeing only the total cannot always tell them apart.

Store each block’s total s and maximum prefix sum p including the empty prefix. For consecutive blocks A and B combine them as

`(sA + sB, max(pA, sA + pB))`

Every prefix ends in A or extends all of A into B. Start with (0, 0). Compare the final maximum with the limit. Taking the larger local maximum alone misses the crossing in (+2) followed by (+2) at limit 3.

A direct scan can stop at the first crossing and needs no stored block summaries. Summaries become attractive when editing one block among many and reusing the others. They do not identify the first crossing time by themselves.

Stop when a cheap discriminating test is available or the candidates reduce to an existing solution. Return the useful distinction, costs and unresolved assumptions. Check for earlier work with `map-prior-art`, implementation tradeoffs with `design-algorithms` and empirical comparisons with `challenge-baselines`.
