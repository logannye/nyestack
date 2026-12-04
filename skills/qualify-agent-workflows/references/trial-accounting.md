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
