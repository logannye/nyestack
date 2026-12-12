# Track independent scientific review across revisions

Start with a [claim record](records.md) in either supported study format. Keep the private event history separate from a public or anonymous paper. Use study-local pseudonyms. Limit the log to the evidence locations, access conditions and conclusions actually needed for review.

## Try the worked correction

From the skill folder run

```sh
python3 -IB scripts/check_research.py inspect examples/study.json --history examples/history.json
python3 -IB scripts/check_research.py check examples/study.json examples/review-with-history.json --history examples/history.json
```

The [original objection and response](../examples/history.json) concern the table. The original statement claimed a decline for every weighting. Pooling all four cases gives a gain of 1/4. Equal task weights give a decline of 1/6. The reviewer checks the correction and narrows the conclusion. The [protected review example](../examples/review-with-history.json) binds the revised claim fingerprints, the independent difference and the ordered history. These synthetic reviewer identities demonstrate the format only.

Try removing the final decision in a separate copy and run `inspect` again. The response awaits judgment. The table reopens, the dependent abstract is blocked and the separate lemma still has its own fingerprint. An ordinary review without history keeps the original interface. A pinned review with history always requires that log.

## Preserve the record

Before circulation, register the assignments for the current claim versions. Use the fingerprint of the exact statement and its support in the corresponding archived study. Keep previous snapshots, independent assignment inventory and reviewer access records outside the responding worker's control. Store readable prior wording or a link to it in the question. Use one assignment ID per independently answerable objection. Record independent assessments before reconciliation.

The history is a UTF-8 JSON object containing `version` (integer 1) and an ordered, nonempty `events` array. Each event has `id` (stable assignment ID), `action` and exactly the fields below. All event values are nonempty strings. Use the [same identifier rules](records.md) for IDs and sibling filenames. The array order defines chronology. Record what the reviewer saw and when in `access`, distinct from the verdict.

| Action | Other required fields | Meaning |
|---|---|---|
| `assign` | `claim`, `revision`, `reviewer`, `owner`, `question` | Register a new ID. The reviewer and response owner must differ. Revision is the claim fingerprint. |
| `report` | `reviewer`, `access`, `location`, `verdict`, `severity`, `reason`, `test` | Give the precise exhibit or step, strongest evidence and decisive check. Use `clear` with `none`, or `object` or `refute` with `minor`, `major` or `critical`. A gap and a disproof have different force. |
| `respond` | `owner`, `target`, `answer`, `file`, `sha256` | Answer an objection, refutation or dispute. A voluntary withdrawal may also follow a completed live review. Target the reviewed or revised fingerprint, or the literal `withdrawn`. Preserve a nonempty local evidence file beside the history, with its lowercase raw SHA-256. Use a fresh filename for changed evidence. |
| `decide` | `reviewer`, `access`, `target`, `verdict`, `reason` | The assigned reviewer judges that exact response. Use `resolve`, `narrow` (changed fingerprint), `withdraw` (withdrawal only), or `dispute` (keep open for another response). Preserve remaining disagreement. |
| `reopen` | `revision`, `reason` | Reassess a completed live assignment. Append a fresh report. Address an outstanding finding through a response and decision instead. |

Each open assignment holds its claim even if another reader approved it. Reassess every stale assignment for a changed claim. For a withdrawal, remove the claim from the active study, correct its dependents and retain the reviewer decisions for that ID. Obtain each assigned reviewer’s withdrawal decision. Never reuse a retired ID for another claim or artifact. Give a later replacement a new claim ID. A negative observation is generally worth preserving as a live, scoped result.

## Check continuity

On `inspect`, the history checkpoint contains the number of events in `length` and the canonical SHA-256 of `["review-history-v1", events]` in `sha256`. Use the [record digest convention](records.md). After independently checking the evidence and response, the reviewer includes this checkpoint under `history` alongside `claims` and `differences`. Protect that review separately. An investigator fabricating both sides of a comparison can also fabricate a log.

On revision pass the earlier trusted review as `--previous earlier-review.json` in addition to `--history` on either command. The earlier events must be an exact canonical prefix. Each previously reviewed claim must still exist or have a reviewed withdrawal for that exact prior fingerprint. Use `check` with a separately reviewed **current** record. Keep the earlier protected input under controller ownership and require the flag in the project workflow where continuity matters. Without the earlier pin the checker tests the supplied snapshot only.

A malformed transition or untrusted checkpoint exits 2. An open, stale or missing assignment outcome exits 1. Inspect never returns current. Successful check means declared history and evidence agree. Only assignments in the supplied log are tracked. Reconcile the expected roster independently. A hash cannot establish who wrote a report, when they saw the data, whether a correction really narrows a claim, or whether unregistered statements remain in the paper.
