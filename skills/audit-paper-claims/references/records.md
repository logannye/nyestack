# Replay a small research record

The optional Python 3.10+ checker works offline and writes only to standard output or error. Start in this skill's directory. Use a separate copy of the [worked study](../examples/study.json) for edits.

```sh
python3 -IB scripts/check_research.py plan examples/study.json
python3 -IB scripts/check_research.py inspect examples/study.json
python3 -IB scripts/check_research.py check examples/study.json examples/review.json
```

The revision gains two correct answers on task A (three cases) and loses one on task B (one case). Giving every case equal weight yields +1/4. Giving each task equal weight yields (2/3 − 1)/2 = −1/6. The frozen question uses the latter. The same observations support opposite headlines under different questions. Neither difference establishes performance on unseen tasks.

## Prepare a study

Use UTF-8 JSON without duplicate keys. Version 1 takes exactly the fields in the example. IDs and sibling file names begin with an ASCII letter or digit and contain up to 128 ASCII letters, digits, periods, underscores or hyphens. Use distinct IDs across the three maps. Work on a stable local snapshot.

- `artifacts` maps IDs to nonempty regular files beside the study. No links. Include the exact proof, analysis or other evidence that matters.
- `comparisons` maps IDs to frozen paired binary experiments. Use immutable protocol and distinct arm IDs bound to the actual versions by the study controller. Specify a record filename, total attempt budget of at least two, weight (`case` or `group`) and nonempty case roster. Each case has a group for averaging and a source family for overlap checks.
- `claims` maps IDs to exact text and a nonempty `uses` array of distinct evidence or claim IDs. Supply at least one claim. Resolve every reference, use all evidence and avoid cycles. For a theory paper use empty comparison and difference maps and cite the proof files.

Run `plan` before observing outcomes. Protect the plan hashes and the actual protocol, code, data, assignment and access records separately. Each hash covers the JSON array containing `paired-binary-v1`, the comparison ID and its entire specification. JSON hashes use SHA-256 over Python's ASCII JSON encoding with sorted keys and compact separators. Artifact contents are hashed as raw bytes.

## Account for attempts

The [attempt log](../examples/attempts.json) carries the frozen plan hash. Account for exposure across contributors and versions. Declare complete coverage only with independent support. List previously seen source family IDs. Overlap with the roster or incomplete coverage holds the comparison.

Record every attempt in order. Number from one separately for each arm. A documented infrastructure interruption before completion can consume a retry within the total budget. Complete each arm exactly once with an integer 0 or 1 for every case. Preserve other failures outside this narrow format and hold the analysis. Never repair a changed plan by relabelling old observations.

## Review independently

`inspect` reports unreviewed fingerprints. A reviewer should reconcile the source history, recompute the candidate minus baseline difference independently, read the actual manuscript and evidence, then protect a [review](../examples/review.json) separately. Supply each reviewed claim's lowercase SHA-256 and each primary difference as an exact reduced fraction or integer string. Automatically copying inspection output into the review defeats the check.

Only `check` can return `current`. Exit 0 means the requested operation succeeded. Exit 1 holds a record for review. Exit 2 indicates an invalid invocation or input. Correct the reported problem and rerun the same command. A changed table claim reopens its review and blocks the dependent abstract. The independent lemma stays current. Preserve earlier reviews and explain withdrawals.

This checks declared consistency. It cannot authenticate a review, discover unreported trials, certify independence, read unregistered claims, establish statistical significance or prove a theorem. For other outcomes or study designs, use a suitable independent analysis and track its evidence as artifacts.

## Check whether a gain transfers to a measured outcome

Run `python3 -IB scripts/check_research.py inspect examples/transfer.json` on the [paired study](../examples/transfer.json), [protocol](../examples/transfer.md) and [losses](../examples/losses.json). Mean loss falls from 1 to 19/20. The relative target is met exactly. Family B loses 1/10, so the overall criterion is missed. Equal family weights would show no gain. The example has no external review.

Version 2 keeps the same maps and retry accounting. Use it for paired scalar outcomes with a common unit. Every comparison in this version uses decimal scores. Register the frozen protocol as an artifact, cite it in the study and use its ID in `protocol`. Include immutable hashes of inputs, programs and the rounding rule in that file. The plan hashes the array `["paired-decimal-v2", comparison_id, spec, protocol_fingerprint]`. The last item is the digest of `["artifact", filename, sha256_of_file_bytes]` under the same canonical JSON convention. A changed protocol invalidates the old attempt log. Separate locked records must establish timing and authenticity.

Add a `metric` object to each comparison. Freeze all six fields.

- `unit` names the measured quantity. Record each score and the nonnegative `margin` as quoted base-ten strings with at most 30 digits on each side of the optional decimal point. Use a leading minus for negative scores, one zero before a fractional value below one and no exponent. Exact arithmetic applies to these recorded values. Check sensitivity to upstream rounding.
- `direction` is `lower` or `higher`. Differences always mean candidate minus baseline. Negate the difference for a lower-is-better gain. The gain must reach the margin. Zero allows a tie.
- `scale` is `absolute` in the declared unit or `relative` as a fraction of the strictly positive weighted baseline mean. A margin of `"0.05"` in relative mode means 5% of that mean. Never average per-case ratios.
- Set `guard_groups` to true to require no adverse group mean. Every regression appears in the report even with the guard off.
- `purpose` is `confirmation` or `diagnostic`. Only the latter allows `incomplete` coverage or known overlap. Keep every known source in the exposure log. A diagnostic remains exploratory even when the criterion is met. Reserve fresh evidence for confirmation.

Review the raw differences and the direction, scale, guard, exposure and protocol separately. A current review can correctly record a missed criterion. A met criterion can still lack review. Assess uncertainty, joint decisions across outcomes, priority and the scientific claim independently. Never use a successful exit as a promotion signal.

## Keep objections through revisions

For a contested result, add an optional [review history](history.md). It records who was assigned each objection, what they saw, the response evidence and the decision for the exact version. An unresolved objection reopens the affected claim and blocks downstream statements.
