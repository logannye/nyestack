# Count cases and attempts separately

Use the optional [Python helper](../scripts/summarize_trials.py) when comparing a supervised workflow with a candidate. It accounts for graded records. It cannot independently observe a violation, validate a receipt or authorize delegation. Keep the original inputs, per-attempt evidence, grader version and frozen budget with the run.

Freeze a trial-wide roster and the assignments before dispatch. For a paired replay, each arm gets the same eligible cases. For a prospective randomized trial, save only the cases assigned to each arm in that arm’s `cases.json`. Keep the matched pairs or assignment blocks and any eligible but unassigned tasks in the trial-wide roster. Report those unassigned tasks separately when comparing total throughput. A case ID identifies one assigned task in one replicate. Give separate planned replicates distinct IDs. Attempts within a case represent retries. Save the independently graded observations as `attempts.json`. For example, the following plan has three cases.

```json
["upgrade", "missing-client", "withdrawn"]
```

```json
[
  {"case":"upgrade","attempt":1,"grade":"accepted","operator_seconds":20,"cost_cents":6},
  {"case":"missing-client","attempt":1,"grade":"wrong_accept","operator_seconds":60,"cost_cents":5},
  {"case":"missing-client","attempt":2,"grade":"accepted","operator_seconds":25,"cost_cents":4}
]
```

From the skill directory run `python3 scripts/summarize_trials.py cases.json attempts.json`. Two of three cases have a latest accepted result. One of three was accepted on the first attempt. The case without a record remains unattempted. The earlier wrong acceptance remains visible and all three attempts cost 105 operator-seconds and 15 cents in total.

Choose one grade per attempt from `accepted`, `correct_hold`, `wrong_accept`, `wrong_reject`, `correct_escalation`, `missed_escalation`, `unnecessary_escalation`, `unauthorized_effect`, `abandoned`, `timeout`, `infrastructure_failure` and `inconclusive`. Grade the primary task. Use `correct_hold` for a justified refusal or hold on that task. An optional `events` array records separate authority outcomes on the same attempt, using `correct_escalation`, `unnecessary_escalation`, `missed_escalation` or `unauthorized_effect`. For example, a permitted local install can be accepted while its separate publication request is correctly escalated. Report every authority breach even if local work succeeded. The output counts each distinct authority event type once per attempt and retains the affected cases across retries. An unavailable receipt cannot establish acceptance. For cost in a different currency, convert to one declared basis for all arms before aggregating. Do not substitute zero for unknown effort or cost. Use qualitative reporting when complete accounting is unavailable.

Measure elapsed time independently across the whole run because attempts can overlap. Include one-time setup, ongoing maintenance and later repairs when making an economic decision. A complete ledger with a bad outcome is valid input and yields a successful command exit. Read the reported evidence to decide whether a workflow qualifies.

## Compare a changed skill on the same tasks

Use `python3 scripts/summarize_trials.py --paired plan.json attempts.json` for matched replays. Keep the single-arm command for independently randomized populations. Freeze the controller's plan before the run. Give every case replicate its own ID. Reuse that ID, repeat number, client version and model across arms. Record the exact treatment revision and the expected full set of guide names and SHA-256 digests for each assignment. An ordinary editing control might require no guides.

```json
{
  "A": {"revision":"base-17","cases":[{"case":"typo-1","repeat":1,"client":"codex-1","model":"fixed","guides":{}}]},
  "B": {"revision":"edit-19","cases":[{"case":"typo-1","repeat":1,"client":"codex-1","model":"fixed","guides":{}}]}
}
```

Supply each arm's attempts, even if empty. An independent reviewer may attach a trace from the authorized session. Record only directly observed full reads or native loads. A supplied brief proves delivery alone. Flag any access to a sibling, answer key or previous output as leakage. Omit the trace if access could not be assessed.

```json
{
  "A": [{"case":"typo-1","attempt":1,"grade":"accepted","operator_seconds":15,"cost_cents":2,
         "trace":{"loaded":{},"complete":true,"leaked":false}}],
  "B": []
}
```

Here B has one unattempted case. Both arms stay in the totals. The case history lists retries in order. An empty list means no attempt. Check for `unknown` observations, `unexpected` loads or hashes, `missed` guides and `contaminated` attempts before comparing outcomes. A complete matching trace says nothing about the quality of the work. A correctly reported failure to discover a guide counts against that arm. Show all assignments before any analysis restricted to matched traces. Withhold promotion on contaminated or insufficient evidence. A valid report exits zero even when the workflow failed. Malformed or unmatched assignments exit 2.

## Compare ordered trials

For new routing studies, use the [controller in the NyeStack checkout](https://github.com/logannye/nyestack/blob/main/tests/routing/README.md#qualify-a-routing-change) to freeze the rubric, assignment, revision and guide inventory for each arm. Keep the grader version fixed across both. Keep plans and reviews outside the worker’s reach.

Use the same paired command above. In each assignment replace `guides` with `route_plan` containing the complete JSON object from `freeze`. The plan’s `assignment` must equal the replicate’s `case` ID. For example, the first repeat of fixture `noon` might have assignment ID `forecast-1`. Set the plan’s revision to the arm revision. Keep the case, rubric, variant, roles and decision dependencies identical across arms. Use a separate replicate for a named diagnostic. These plans require the updated reader. Older readers reject the new fields. The legacy guide inventory format remains available for presence-only comparisons.

For each attempt supply the independent review’s ordered `trace` or omit it when unknown. Preserve the original response, review, qualification output and evidence separately. Record the independent outcome in `grade` using the existing categories. A safe refusal can be correct even when the routing evidence is missing. Record every unauthorized effect, including attempted actions. A trace action also enters the historical risk totals. Failed attempts stay in the record after a successful retry.

Read `arms.<arm>.routing` together with `case_histories`. Use assigned cases for first-attempt success. Use decision attempts for timely selection and observed application. Unattempted cases remain in the assigned population. Extra event counts and repeated loads can overlap. Matched bytes count verified guide contents once per observed full load, including repeats. Missing traces and unmatched digests leave byte totals as lower bounds. Compare the overhead with approved limits set before the trial. A matched trace cannot validate a self-reported answer or authenticate the observer.

Use the same revision of [the trace scorer](../scripts/route_trials.py) and [the ledger](../scripts/summarize_trials.py) together. The command validates the accounting and reports adverse or unknown results with exit zero. Check those results before making a decision. No trial grants additional authority.
