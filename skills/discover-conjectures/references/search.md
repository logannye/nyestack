# Search finite tables for sufficient conditions

Use this example to reproduce a small discovery, replace the tables with your own, or adapt the separation between search and challenge to another language. Python 3.10 or newer reads two local files. It evaluates no user code.

From the installed skill directory, run

```sh
python3 -IB scripts/discover.py mine examples/development.json
python3 -IB scripts/discover.py challenge examples/development.json examples/challenge.json
```

## What happened

The [development table](../examples/development.json) records natural numbers by decimal ID. The properties are oddness, a nonzero remainder modulo 3, and a last decimal digit of 7. The target is whether the square leaves remainder 1 modulo 24. Recompute these facts from the IDs before relying on the example.

Of seven conjunctions up to width two, two minimal rules cover at least two rows without error.

| Premise | Positive cases | What breaks when a term is removed |
|---|---|---|
| ends7 | 7, 17 | The empty premise admits 14. |
| avoids3 and odd | 5, 7, 17 | Dropping avoids3 admits 9. Dropping odd admits 14. |

The [challenge](../examples/challenge.json) tests the same two rules. The first fails on 27. The second applies to 11 and 25 and survives both. Neither premise holds for 8. A surviving sufficient condition still leaves necessity open.

For every natural number n, write r = n mod 24. Squaring and reducing gives the same residue for n and r. Divisibility by 2 and by 3 is unchanged because both divide 24. Thus it suffices to check the equivalence on the 24 possible residues. [Square.lean](Square.lean) proves the reduction and checks every residue. Replay with Lean 4.29.1 using `lean -DwarningAsError=true --stdin < references/Square.lean`. The theorem covers natural numbers with exact arithmetic. It makes no claim about machine overflow, the search implementation, other feature meanings or novelty.

## Supply a study

- Use UTF-8 JSON objects of at most 2 MiB per file, with unique keys. IDs contain 1–64 ASCII letters, digits, underscores or hyphens. Each `rows` object maps 1–1024 distinct case IDs to objects containing exactly one Boolean for the target and every feature. Resolve unknowns first. Use public or opaque IDs since the output includes witnesses.
- Development takes exactly `version` (integer 1), `features` (1–16 distinct IDs), `target` (another ID), `max_terms` (1–4, at most the feature count), `min_support` (1 through the row count) and `rows`.
- Save the development bytes, script version and search output independently. Challenge takes exactly `development_sha256` from that output and `rows` with disjoint IDs and the same columns. It recomputes the development rules before testing. Preserve the returned challenge digest too. A matching hash detects drift against that copy. Neither the hash nor disjoint IDs establish independent origins, correct observations or absence of prior exposure.
- Exit 0 means the search completed, including empty results and refutations. Inspect every status. Invalid inputs give exit 2 with a repair on stderr and no report.

## Read the result

The script visits every set of up to `max_terms` positive features in increasing size then lexical order. The empty set matches all rows. A rule qualifies when at least `min_support` rows match and every matching row has a true target. Minimal means no proper subset qualifies. Deleting terms only increases coverage, so each immediate deletion must admit a negative witness. Every smaller subset then also admits one. This gives one checkable witness per necessary term. A universally true target yields just the empty rule. An empty list of rules excludes only this bounded search space on the supplied rows.

Support counts matching rows. Challenge reports `refuted` for any failure, `unexercised` for zero matches and `unrefuted` for positive coverage without failure. Witnesses use the lexically first matching ID, which need not be the smallest mathematical object. Counts refer to rows, even when the same feature pattern repeats. No population probabilities follow from these counts.
