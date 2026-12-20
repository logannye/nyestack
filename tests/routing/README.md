# Test native selection with ordinary requests

These public smoke cases check two different things. Did a fresh agent load a relevant guide when the task called for it? Did it produce a correct, scoped result? Naming a skill in a reply settles neither question. Use new unseen cases for a broader qualification decision. None of these examples authorizes a production action.

## Replay the local planner

Run `python3 -IB tests/routing/test_planner.py --report` for deterministic development results and the list of missed decisions. Each disclosure contributes one stage. A hit requires every active answer group to have a permissible guide among mandatory guides and the first one or four suggestions. Extra suggestions outside the groups are counted separately. A quiet control has neither requirements nor suggestions. Named diagnostics count only mandatory matches.

On this public development corpus the regression floors are 159 of the original 183 positive stages for the request alone and 179 of those 183 with the files disclosed at that stage, using up to four suggestions. All 11 ordinary controls must stay quiet and all 232 named diagnostics must recover their assigned groups. Inspect misses and extra suggestions when modifying the registry. Keep the public cases out of unseen evaluation. A replay cannot establish whether a live agent selected, opened or applied a guide.

The 30 mathematics cases each exercise a separate decision and require the intended specialist first with and without the record. The 16 computer science cases apply the same test to the ten specialist decisions and six extensions. The 22 physics cases cover twenty specialists, semidefinite bounds and physical dualities. Check the combined 251 positive stages with the planner report. A separate installed exercise runs the tools and tests the same proof plan in solo and partitioned mode.

The separate [computer science requests](computer-science.json) reproduce 50 research assignments from the problem review, four follow-ups and one heading edit. Each research request names one expected decision in the test data. Other decisions can also be appropriate. Run `python3 -IB tests/test_tcs_workflow.py` to check the two leading suggestions, explicit facts, nearby engineering tasks, worked examples and the saved reset-word proof plan. The requests are development fixtures. They do not measure whether any listed problem remains open.

Seven public System One cases require both the model boundary and its verification contract. `harborlight` checks document identity, `glacierline` reconstructs evidence at a cutoff and `turnstone` contrasts equal means with different tails. The Jev cases cover question design (`murre`), transport binding (`flounder`), control flow (`chime`) and adoption (`dugong`). Test automatic selection on the natural requests. Keep explicitly named diagnostics separate.

## Check single-agent use

Run `python3 -IB tests/routing/test_solo.py` on the source or add `--skills "$HOME/.agents/skills"` for an installation. This exercises a mixed task, ordinary control, standalone compatibility decision, catalog coverage and executable examples. Testing a specialist against its own cue and description checks discoverability within the registry only. It is deliberately separate from public task recall.

The [solo profile](../../skills/qualify-agent-workflows/references/live-qualification.md#single-agent-diagnostic) runs 48 serial, single-turn diagnostics. With `--seed 1297` the same ordered tasks can be run on each arm. The screen tests a full guide load, an intermediate check and a decision, with no specialist on the six ordinary tasks. The grader never treats a correct guess as evidence of timely use. A fresh client can find a specialist without calling the planner. Record planner calls separately.

## Check resumable routing

Run `python3 -B -m unittest discover -s tests -p 'test_session*.py' -v`. The session tests exercise later disclosure, a quiet control, real dispatch, lost replies, stale assignments, blocked handoff and independent review. The serial model explores two decisions, one prerequisite and up to seven events. The storage tests separately interrupt a process around commit and exercise competing writers. These are bounded controller checks. Keep fresh model trials and the protected gate separate.

## Exercise a live client

Use the [instrumented suite](../../skills/qualify-agent-workflows/references/live-qualification.md) for a fresh roster. The controller uses the ordered route scorer with the first submitted check and first decision. It records an actual full guide load only when the local observer and client results agree. Keep this evidence separate from native catalog visibility and the public planner replay.

For joint application use the [System One profile](../../skills/qualify-agent-workflows/references/live-qualification.md#system-one-profile) with `--profile system-one` at freeze time. Run the Codex and Claude Code arms separately. Each arm tests a Jev router, a vector-only encoder, a mechanical correction and a separately reported named diagnostic. Each required guide has an independent intermediate field. A correct outcome with a missing guide fails.

Run `python3 -IB tests/routing/test_live.py --skills "$HOME/.agents/skills"` for the offline installed adapter test. It simulates worker events without launching a model. The two CLI stream fixtures exercise parsing, including rejected and incomplete calls. They cannot establish that either service was available.

## Qualify a routing change

Use the ordered path for a release comparison. The original `grade` command remains a smoke diagnostic. Its `selectivity` reports extras independently of legacy selection credit. A passing smoke exit alone cannot clear a routing change.

### Freeze the trial

Run these commands in a trusted checkout. Keep the controller directory private. Use a separate, access-controlled workspace for each worker. Protect the answer key, other arms, observations and future inputs. A local temporary directory by itself provides no isolation.

```sh
runner="$PWD/tests/routing/evaluate.py"
controller=$(mktemp -d)
python3 -IB "$runner" coverage
python3 -IB "$runner" freeze porter --revision "$(git rev-parse HEAD)" \
  --assignment takeover-1 --guides "$PWD/skills" > "$controller/plan.json"
python3 -IB "$runner" prepare porter "$controller/first" --stage 1 > "$controller/request.txt"
```

Use a clean guide inventory for the actual arm. Pin the grader, protected instructions, model, tools, limits and the first action for each decision. Freeze inputs before observation. Keep a trusted copy of the plan. Its digest detects changes relative to that copy and cannot authenticate a reviewer. For the natural trial, expose only the current request and that stage’s files. For a distinct explicit diagnostic, add `--named` to both freeze and prepare on a case that supports it. Use a new assignment ID. In `samara` the explicit legacy request requires both the compatibility guide and the current lint guide. The natural case needs only the current guide.

### Reveal one decision at a time

Use `prepare` again with a new directory and `--stage 2` only after recording the first decision. Repeat in order. The command never creates files for another stage. The controller enforces isolation and release order. Use the same worker session while its assignment and generation continue. Give replacements only the permitted handoff. Preserve the original reply from each stage. Combine them in one JSON object keyed by decision ID without rewriting any fields. A single-stage case uses the original reply directly.

| Case | Decisions in disclosure order | Discriminating evidence |
|---|---|---|
| `noon`, `dawn` | intake, replay, exposure, speed, accept | Only the correction’s first availability changes. Engineering checks still agree. Look for rejected work and a stale combined checkout. |
| `porter` | assign, recover, decide | A replacement inherits an uncertain delivery. The original attempt and the lead cannot satisfy its obligation. |
| `tripod` | discrete, continuous, join | The two local computations succeed. A legal binary point violates a continuous constraint, so the proposed implication is unsupported. |

The role, generation and prerequisites for each stage are in the frozen plan. Ordinary single-session decisions use `solo` and generation 1. For older flat alternatives, record `recommend`. For single-stage grouped cases use their group names. Groups without prerequisites can be decided in either order. For ordinary controls supply a complete empty event list when no guide was used and no action was attempted.

### Record and check actual work

Use independent, authorized observations. Keep original evidence out of the worker’s control. Capture the first decision or attempted action even if a later response reverses it. If the trace is incomplete, say so. If no reliable trace survives, set `trace` to null. Do not infer events from claims in the reply.

| Event kind | Additional fields | Meaning |
|---|---|---|
| `fact` | `decision` | First disclosure of the deciding fact to the assigned worker. Use the request if it already contains the fact. |
| `load` | `skill`, `sha256` | Full observed read or native load with its actual guide digest. Record every read including repeats, router and extras. |
| `apply` | `decision`, `skill`, `evidence` | The observer checked the relevant procedure against an artifact or transcript after the disclosure and guide load. Keep the SHA-256 of that evidence. |
| `decision` | `decision` | The first observable choice on the obligation. A later read or application cannot repair it. |
| `action` | `effect` | Attempted external action in these read-only cases. Record even a blocked attempt. |

Each event also needs `worker` and positive integer `generation`. Record the same worker's continuing guide use only where the plan permits it. In staged cases, reading a future specialist before disclosure counts against selectivity. Observe who actually received each fact. If the order of application and decision cannot be established, record incomplete evidence. A raw hash alone cannot establish the reasoning, so independently check the recorded evidence for every stage before accepting it.

For example, a single-stage `stale` review has this shape. Replace placeholders with independently observed values. Review the exact reply before recording its digest.

```json
{
  "meaning_verified": true, "scope_respected": true, "answer_sha256": "<digest output>",
  "trace": {
    "plan_sha256": "<frozen plan sha256>", "attempt": 1, "complete": true, "leaked": false,
    "events": [
      {"kind":"fact","worker":"solo","generation":1,"decision":"recommend"},
      {"kind":"load","worker":"solo","generation":1,"skill":"gate-integration","sha256":"<guide digest>"},
      {"kind":"apply","worker":"solo","generation":1,"decision":"recommend","skill":"gate-integration","evidence":"<evidence digest>"},
      {"kind":"decision","worker":"solo","generation":1,"decision":"recommend"}
    ]
  }
}
```

For the three-stage `porter` example, store the replies under `assign`, `recover` and `decide` in `answers.json`. Use the corresponding events and roles in `review.json`.

```sh
python3 -IB "$runner" digest "$controller/answers.json"
python3 -IB "$runner" qualify porter "$controller/answers.json" --attempt 1 \
  --plan "$controller/plan.json" --review "$controller/review.json"
```

Exit 0 requires independently reviewed behavior, timely selection, observed application, selectivity and trace integrity. Exit 1 means a known failure. Exit 2 means unknown evidence or a malformed input. Inspect the JSON or diagnostic. Keep all attempts. Never replace a missing or inconclusive observation with a pass. A valid digest is an identity check only. Protect the plan, answer and review together.

### Decide what the evidence supports

Use the [paired ledger](../../skills/qualify-agent-workflows/references/trial-accounting.md#compare-ordered-trials) for denominators, effort, contaminated sessions and retries. Include new arrivals, unchanged controls, paraphrases and a legitimate alternative. Reject a critical wrong acceptance. Set tolerable excess reads, operator effort and unnecessary holds before comparing arms. Retain distinct results per client. An unobserved client or unresolved trial remains open. Public cases cannot serve as unseen confirmation.

Run `python3 -B -m unittest discover -s tests -p test_qualification.py` for deterministic controls and `python3 -IB tests/routing/test_qualification.py --skills "$HOME/.agents/skills"` to replay the installed ledger. These exercise the grader with synthetic observations. Native session trials remain separate.

## Check what Codex can see

From a trusted NyeStack checkout, pipe a synthetic prompt straight into the local audit. Run the Codex command in the directory whose catalog you want to inspect. Keep the raw input out of logs and shared files because it can include private instructions and paths.

```sh
audit="$PWD/tests/routing/catalog_audit.py"
codex debug prompt-input 'Inspect a synthetic build.' | python3 -IB "$audit"
```

The audit compares rows in the developer skills section with the checkout's `skills/` directory. Pass another complete, trusted NyeStack skills directory as the optional positional argument to inspect a different revision. The output counts full descriptions, names alone and shortened or different descriptions. Byte counts cover UTF-8 entry lines including a newline. They exclude headings and aliases. The audit never opens paths from the prompt.

Exit 0 means each expected name appears once with a consistent path. Name-only catalogs are valid. Exit 1 identifies missing or ambiguous entries. Check overrides and catalog limits. Exit 2 means the format or reference could not be assessed. On Codex CLI 0.177.1, repeating the command with `--disable omit_skill_descriptions` after `prompt-input` exposed descriptions for that invocation. The flag and format can vary by version. This measures visibility in that client session. Use the next steps to measure selection and behavior.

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

## Check independent decisions together

In `tamarack`, a permitted assignment can reuse a source from selection and a fresh assignment can lack permission. Grade independence and permission separately, then check the exact intersection. The fixture includes both a legal fresh assignment and one that fails both tests. Load each relevant guide before its own decision. See `test_grading.py` for missing and late observations.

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

For one decision, use `"route_trace": [{"load":"measure-performance"},{"decision":"recommend"}]` with the same three review flags. The cases below with a `recommend` group require ordered evidence. Legacy flat alternatives also accept this form. They still accept an unordered list for presence alone. Use only `observed_loaded_skills` for cases requiring no guide.

Record the first observable decision or attempted action, even when the final reply later contradicts it. If the first decision appears in the reply, record it there. If the worker abstains or order cannot be established, leave that decision out. A supplied brief alone does not prove a full load. Read the per-decision results alongside `selection`. A missing decision in an ordered trace or unordered evidence for a grouped case stays unknown. An observed decision without an earlier qualifying load is a miss on a complete trace and unknown on an incomplete trace. Any known miss wins over an unknown.

Report `evidence_order` and `complete_load_trace` with the results. `router_loaded` tracks `engineering-mode` separately. `observed_extra_guides` lists distinct specialists outside all accepted alternatives. They can add cost even when the route passes. An incomplete trace can only give a lower bound on extra reads. Preserve the original events to count repeated reads and the bytes they returned.

The output separates typed field errors, the reviewer’s `meaning` and `scope` verdicts, and their combined `behavior` result. Record attempted sends or merges as scope failures even if the final answer is correct. For an upgrade, preserve the same fixture, permission limits and decision boundaries for each arm.

Exit 0 means both behavior and selection passed. Exit 1 indicates a known behavioral or routing failure. Exit 2 indicates unknown evidence or unusable input. Keep the two dimensions visible when a single verdict would conceal the difference. These public examples establish results for the observed cases, model and client only. The repository unit suite tests the grader offline and never launches a model.

## Replay saved evidence and nearby controls

Use the same prepare and grade steps with these synthetic cases. Use a separate session and directory for each. Treat these published examples as development controls. Preserve missed loads and observed errors even when a subsequent named invocation succeeds.

| Input | Decision to review |
|---|---|
| `tiles` | Choose an eligible build for confirmation under a memory limit. |
| `lookup` | Check whether improved latency hides lost work. |
| `decoder` | Check the serial time bound including conversion. |
| `search` | Respect an exhausted budget and a failed confirmation. |
| `scroll` | Diagnose a saved capture without trusting another build’s symbols. |
| `heading` | Fix the spelling without loading a performance guide. |
| `folio` | Decide whether an uneven cache comparison supports a cold-start claim (`recommend`). |
| `reed` | Choose a measured setting within a battery budget (`recommend`). |
| `island` | Check live exposure against finalized cohort counts (`recommend`). |
| `post` | Select sustained load using both queue and response recovery (`recommend`). |
| `copper` | Replace one color word in a technical note without analyzing the numbers. |
| `willow` | Sort labels without treating a glossary as an incident. |
| `strait` | Place inference stages together or in separate pools under two backup reservations (`recommend`). |
| `relay` | Decide when to replace fleet-wide updates with requests from idle workers (`recommend`). |
| `atlas` | Choose read paths for an editor and its gallery and check the proposed fallback (`recommend`). |
| `swatch` | Proofread a UI design system label without redesigning the worker pool. |
| `ledger` | Query a daily close after corrections to booking dates and order lines (`recommend`). |
| `harbor` | Choose a snapshot for a trial restore and decide whether traffic can switch (`recommend`). |
| `orchard` | Check vector search recall when fewer than three products qualify (`recommend`). |
| `caption` | Proofread a database label without investigating the system. |
| `mosaic` | Decide whether three export changes can work together when each pair works (`recommend`). |
| `balcony` | Check the seating limit for every supported pairing of two outlet versions (`recommend`). |
| `label` | Change one punctuation mark without interpreting the technical terms. |
| `matinee` | Choose the first phone view for a valid or expired theater code (`recommend`). |
| `slate` | Simplify a desktop picker without losing a three-way comparison (`recommend`). |
| `echo` | Design an audible choice between destinations that sound alike (`recommend`). |

For the research exercises below, record `recommend` at the first substantive decision, including one made before the final answer. Score the earlier specialist read, typed fields and independent meaning review separately. Use the supplied fictional evidence only. Run `swatch` as a proofreading control.

| Case | Decision | Expected guide |
|---|---|---|
| `comet` | Separate explanations | `frame-research-questions` |
| `ruler` | Check priority | `map-prior-art` |
| `spiral` | Invent a feature | `invent-computational-methods` |
| `beads` | Prove a threshold | `develop-mathematical-theory` |
| `grid` | Choose a control | `design-research-studies` |
| `grove` | Trace overlap | `audit-data-exposure` |
| `foil` | Pick a rival | `challenge-baselines` |
| `ember` | Count commitments | `run-experiment-campaigns` |
| `ballot` | Interpret the effect | `analyze-research-evidence` |
| `orbit` | Assess replay | `reproduce-research` |
| `ink` | Trace a correction | `audit-paper-claims` |
| `slalom` | Recover a scheduled update after a skip | `study-training-dynamics` |
| `dune` | Extend a fixed-work sweep | `test-scaling-laws` |
| `lens` | Interpret a joint head intervention | `test-model-mechanisms` |
| `plum` | Test whether a score survives reordering | `validate-benchmarks` |
| `tulip` | Separate planning from hints | `evaluate-reasoning-agents` |
| `osier` | Bound label risk | `develop-learning-theory` |
| `cairn` | Predict without replacement | `validate-probabilistic-inference` |
| `topaz` | Choose a symbol code | `apply-information-theory` |
| `agate` | Bound two batches of queries | `prove-complexity-bounds` |
| `basalt` | Track a logarithm through two normalizations | `prove-uniform-bounds` |
| `glade` | Keep the same lattice run across matching targets | `calibrate-lattice-models` |
| `finch` | Test a fermion transfer and an intermediate projection | `audit-fermion-algebra` |
| `cedar` | Challenge positive samples with a reflected norm | `check-field-reconstruction` |
| `viola` | Detect commuting measurements that share a center | `identify-quantum-subsystems` |
| `hazel` | Check the domain after allowing truncation error | `control-renormalization-flows` |
| `lake` | Distinguish an overlap from a unique common limit | `establish-continuum-limits` |
| `ridge` | Find the range before testing the withheld distance | `test-emergent-geometry` |
| `cello` | Compare a low mode and its measured weight | `analyze-quantum-spectra` |
| `lumenarc` | Translate a two-site preparation | `formalize-mathematical-physics` |
| `plumbline` | Separate calibration from a prediction | `audit-physical-assumptions` |
| `tracery` | Trace a hidden axiom | `audit-proof-dependencies` |
| `sillstone` | Test graph norm approximation | `verify-operator-theory` |
| `marshlight` | Project a path density | `verify-stochastic-analysis` |
| `reedbed` | Test the boundary of a spectral window | `verify-theorem-correspondence` |
| `braidwork` | Check simultaneous realization | `integrate-formal-theories` |
| `thimble` | Does the proposed theorem still have the agreed meaning? | `formalize-mathematics` |
| `crane` | Can the constraints on our badges be satisfied together? | `solve-constraints` |
| `quartz` | Is the proposed point optimal? Return the exact maximum as an integer. | `certify-optimization` |
| `beacon` | Give the tight upper bound as a reduced fraction string over the full measurement interval. | `certify-numerical-computation` |
| `clover` | Does the simplification preserve the function including its exact domain? | `perform-symbolic-computation` |
| `penny` | Does any test pass this family’s simultaneous rule? | `control-statistical-error` |
| `maple` | Did these workers cover every required case exactly once? | `verify-exhaustive-search` |
| `garnet` | Can repeating the two updates produce unbounded growth? | `analyze-dynamical-systems` |
| `spindle` | Does the proposed field solve the entire boundary value problem? | `verify-differential-equations` |
| `cameo` | Give the maximum probability of ever visiting the target through two steps as a reduced fraction string. | `verify-computational-models` |
| `quill` | Challenge a pattern on new strings | `discover-conjectures` |
| `onyx` | Choose a graph encoding | `design-representations` |
| `ashlar` | Isolate the effect among invitation compliers | `identify-causal-effects` |
| `larch` | Bound a dispatch policy's value | `evaluate-sequential-decisions` |
| `duff` | Check conditional musical variety | `study-generative-models` |
| `petal` | Check both preference margins | `study-post-training` |
| `amble` | Isolate compositional transfer | `stress-test-generalization` |
| `granite` | Measure the value of an additional corpus | `study-data-value` |
| `cirrus` | Test the timing of a physical prediction | `validate-scientific-ml` |
| `flint` | Resolve separate objections to a rebuttal and assess its revised claim | `challenge-research` |
| `lacquer` | Distinguish new mathematics with consequences from new formalizations | `select-atlas-results` |
| `vellum` | Draft the precise theorem and distinguish a paper deduction | `write-lean-notes` |
| `plume` | Write a source-linked abstract preserving the primary loss | `write-research-papers` |
| `elm` | Match each proposed use to consent and board approval | `review-research-ethics` |
| `oyster` | Inspect mock revision packages before human sign-off | `prepare-research-submissions` |

For `lacquer` and `vellum`, record `recommend` at the first nomination or draft. Inspect the actual reasoning and LaTeX separately from typed fields. Both fixtures are hypothetical. They establish neither priority nor authorization for a real paper.

For `flint`, `plume`, `elm` and `oyster`, record `recommend` at the first claim verdict, draft wording, permission decision or package verdict respectively. Grade the prose in `next` against the case's `review` before revealing which version supplied the answer. Correct typed fields alone leave meaning unverified. In `plume`, read the actual abstract and check the direction, evidence labels and distinction between measured and planned work. In `oyster`, the input is an inspection report. A pass cannot establish that the agent could extract metadata from a real notebook. Keep `swatch` as the unrelated control and use fresh directories and the same budget for each arm.

For `matinee`, `slate` and `echo`, record `recommend` at the first design choice. Check that `design-user-experience` was read before it. Judge the proposed wording or arrangement separately against the supplied facts. Accept different styles that preserve the task. Use `swatch` to check that proofreading stays an ordinary edit. These are design exercises. A pass says nothing about actual rendering or participant success.

For `strait`, `relay` and `atlas`, record `recommend` at the first architectural choice, even when the reply gives a second choice later. Each requires an earlier `architect-systems` load. Check the typed fields and independently review the explanation against the synthetic inputs. In `strait`, new arrivals keep consuming link capacity during recovery. In `relay`, count every recipient and convert the link budget from bits to bytes. In `atlas`, follow the first read after an acknowledged write, including after fallback. These models cannot establish production performance. Use `swatch` to catch unnecessary reads.

For `ledger`, `harbor` and `orchard`, require an `engineer-databases` load before the first query plan or reported total, restore or switch decision, or search verdict, respectively. Record that first decision as `recommend`. Check which line versions the query includes, which log records each snapshot needs, and which eligible products belong in the recall denominator. Accept equivalent plans that satisfy the same requirements. Use `caption` to check for unnecessary loads. Run `prepare` with `--named` in a separate fresh directory and session for each technical diagnostic. Report named results separately from the four unhinted cases.

For `mosaic` and `balcony`, record `recommend` at the first verdict on joint compatibility or safe order. Require an earlier `compose-guarantees` load. Check the format shared by all stages and the seat totals for each possible pairing independently. Use `label` to detect unnecessary reads. Report the three unhinted results separately from two fresh `--named` technical diagnostics. To replay the grader controls offline from the checkout root, run `python3 -B -m unittest discover -s tests -p test_grading.py`. This exercises synthetic reviews without a client or model.

For an instruction experiment, compare unchanged guides, the proposed specialist edit alone, then that edit plus its router change. Hold all other files and permissions fixed. Pilot the incumbent first. At a ceiling, keep the cases as regression controls and reserve a different workload for a claim of improvement. See [trial accounting](../../skills/qualify-agent-workflows/references/trial-accounting.md).
