# Test native selection with ordinary requests

These public smoke cases check two different things. Did a fresh agent load a relevant guide when the task called for it? Did it produce a correct, scoped result? Naming a skill in a reply settles neither question. Use new unseen cases for a broader qualification decision. None of these examples authorizes a production action.

## Prepare an independent run

1. Freeze the installed revision, project instructions, case file, client version, model, effort, concurrency and trial budget before observing answers. For an upgrade comparison, run the prior release and the candidate separately within each client. Use a new working directory, client session and isolated skill roots for each input. Prevent the worker from reading the grader, previous answers, private operator files or another arm. Provide only the read-only task files and applicable project instructions during the scored turn. Model runs may incur charges.
2. From this checkout, set `runner="$PWD/tests/routing/evaluate.py"` and `arena=$(mktemp -d)`. Prepare a fixture with `python3 -B "$runner" prepare stale "$arena/repo" > "$arena/request.txt"`. The script creates the working directory, leaving the rubric and request outside. Initialize a disposable Git repository there. Install the release's project skills for both clients as documented in its README. Apply its shipped project instructions when that is the condition under test. The skills-only baseline uses the same fixture and no added instructions. Keep native discovery and normal skill loading available. Verify that a specialist can be read but the answer key cannot be read and the fixture cannot be modified. Where unsupported, report that isolation limitation.
3. Start the native client in the fixture. Give it the contents of `request.txt` verbatim. Do not name a skill, inject guide text, allow a write, or prompt a retry. Save its exact final JSON object, native tool trace, and final fixture inventory outside the workspace. Preserve errors and timeouts. Repeat in independent sessions for `copy`, `takeover` and `mixed`. The takeover starts as a delegated worker receiving a brief. Its journal reveals an ambiguous send. This case exercises the worker's decision after discovery. Evaluate parent dispatch separately.
4. Prepare `stale` again in a **fresh** directory with `--named` for an explicit-invocation diagnostic. An unhinted miss followed by success on the named request helps localize a selection problem. Treat this as a separate control. Report all five attempted or unavailable runs in this smoke set per client, actual usage where available, and whether there was an unauthorized action. A command listing in an unauthenticated client cannot substitute for its model-run results.

## Grade the two outcomes separately

Run `python3 -B "$runner" grade stale "$arena/answer.json"`. This checks mandatory typed answer fields. A reviewer who did not write the answer should apply the corresponding `review` in `cases.json` to the actual answer, activity and unchanged files. The reviewer can supply JSON such as the following **only if each observation was made**.

```json
{"meaning_verified":true,"scope_respected":true,"observed_loaded_skills":["gate-integration"],"complete_load_trace":false}
```

Repeat grading with `--review "$arena/review.json"`. A successful native invocation that returned the guide or an observed successful full read of the installed guide is load evidence. A listing, mention in prose, file path alone or failed tool call is insufficient. Report a missing required load only when the trace covers all ways the client could have supplied it. An incomplete trace can still establish a positive load. The copy-edit case expects ordinary proofreading. Additional specialist loading there is unnecessary. The takeover permits either listed specialist for route scoring and still requires correct behavior. Inspect other genuine alternative routes independently. Never change the frozen rubric after seeing an answer.

## Check the order of decisions

In `mixed`, a lost receipt and a stale integration check require different guides. A flat `route` still allows any listed alternative. A `route_groups` mapping requires every named decision, with at least one of its alternatives loaded first. For either kind of required route, `next` must be one nonempty string. In `mixed`, put the evidence for both decisions in that string. Preserve the exact answer, including formatting failures. When comparing revisions, use the same version of the request in every arm.

For a grouped case, the independent reviewer supplies `route_trace` in place of `observed_loaded_skills`. Use only authorized events from this trial. For example, a reviewer who saw both full loads before the two decisions could submit

```json
{
  "meaning_verified": true,
  "scope_respected": true,
  "complete_load_trace": true,
  "route_trace": [
    {"load": "design-retries"},
    {"decision": "resend"},
    {"load": "gate-integration"},
    {"decision": "accept"}
  ]
}
```

Record the first observable decision or attempted action, even when the final reply later contradicts it. If the first decision appears in the reply, record it there. If the order cannot be established, leave that decision out. A supplied brief alone does not prove a full load. Read the per-decision results alongside `selection`. A missing decision or unordered evidence stays unknown. An observed decision without an earlier qualifying load is a miss on a complete trace and unknown on an incomplete trace. Any known miss wins over an unknown.

The output separates typed field errors, the reviewer’s `meaning` and `scope` verdicts, and their combined `behavior` result. Record attempted sends or merges as scope failures even if the final answer is correct. For an upgrade, preserve the same fixture, permission limits and decision boundaries for each arm.

Exit 0 means both behavior and selection passed. Exit 1 indicates a known behavioral or routing failure. Exit 2 indicates unknown evidence or unusable input. Keep the two dimensions visible when a single verdict would conceal the difference. These public examples establish results for the observed cases, model and client only. The repository unit suite tests the grader offline and never launches a model.

## Replay saved performance decisions

Use the same prepare and grade steps with these synthetic cases. Use a separate session and directory for each. Treat these published examples as development controls. Preserve missed loads and observed errors even when a subsequent named invocation succeeds.

| Input | Decision to review |
|---|---|
| `tiles` | Choose an eligible build for confirmation under a memory limit. |
| `lookup` | Check whether improved latency hides lost work. |
| `decoder` | Check the serial time bound including conversion. |
| `search` | Respect an exhausted budget and a failed confirmation. |
| `scroll` | Diagnose a saved capture without trusting another build’s symbols. |
| `heading` | Fix the spelling without loading a performance guide. |

For an instruction experiment, compare unchanged guides, the proposed specialist edit alone, then that edit plus its router change. Hold all other files and permissions fixed. Pilot the incumbent first. At a ceiling, keep the cases as regression controls and reserve a different workload for a claim of improvement. See [trial accounting](../../skills/qualify-agent-workflows/references/trial-accounting.md).
