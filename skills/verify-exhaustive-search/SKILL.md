---
name: verify-exhaustive-search
description: Audit whether a finite search, enumeration or parallel case split covered the promised domain. Check disjointness, pruning arguments and independently replayed outcomes before accepting a count or exclusion.
---

# Account for every case

Freeze the domain, variable order, predicate and result type before assigning work. Distinguish a count of assignments from a count of objects. An encoding with multiple auxiliary extensions may preserve existence while changing the count.

When the claim ranges beyond the search domain, check the [cutoff or induction step](../analyze-minimal-counterexamples/references/cutoffs.md) separately. Retain the finite result if the extension fails.

## Establish coverage, then correctness

1. Give each shard a canonical subset of the original space. Prove their union covers it. For additive counts establish disjointness or explicitly remove overlap. Equal total sizes alone can hide a duplicated case and an omission.
2. Account for every pruned branch. Recheck its bound, contradiction or reduction to another case. For symmetry reductions, establish that every orbit is represented and account for stabilizers before multiplying counts. Leave unsupported reductions open.
3. Reconcile retries, missing returns and inconsistent versions with [coordinate-workers](../coordinate-workers/SKILL.md). Independently replay the predicate or verify a certificate for each subset. A complete list of jobs alone says nothing about the predicate results.
4. Challenge the aggregate with a missing shard, an overlap and swapped counts that preserve the total. Keep the first failing case, a nearby valid repartition and the tested bounds. Report exactly which universe was exhausted.

## Replay the triangle

The [problem](examples/problem.json) matches the Boolean constraints in [solve-constraints](../solve-constraints/SKILL.md). Three [shards](examples/evidence.json) cover prefixes `0`, `10` and `11`, accounting for four, two and two assignments. From this directory with the same release of `engineering-mode` installed alongside it, run

```sh
python3 -IB ../engineering-mode/scripts/science.py verify-exhaustive-search examples/problem.json examples/evidence.json
```

The independent recount gives zero satisfying assignments out of eight. Replacing the last prefix with `10` preserves the apparent total but leaves `11` uncovered. The [checker](scripts/check.py) holds that report. See the [method](references/method.md) for the exact counting domain, implementation limits and alternative valid partitions.
