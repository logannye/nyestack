# Qualify a live workflow

Measure a specific combination of client, requested model, installed guides, task families and observation tools. This is a small instrumented trial. Each client starts a fresh process for each assigned worker. Live calls use the signed-in subscriptions and can consume quota. Only the explicit `run` command starts model work. The package checks run offline controls.

## Decide before running

Use a trusted release and private local controller directory. Keep prompts, receipts, case seeds, reference answers, logs and other workers outside the evaluated session. Use only synthetic inputs. Do not run with an untrusted executable, project hooks, unsupervised third-party tools or personal material in the workspace. Confirm which account and catalog each client uses. If process restrictions, isolation or client access are uncertain, keep the qualification open.

The operational question is whether these workers can handle the selected decisions under the trial's read-only controls. All natural cases in the selected profile must qualify for an arm to pass. A missing worker, missing guide, unsuccessful response, unverified tool exchange, unexpected action, wrong decision, wrong intermediate check or extra specialist prevents a pass. A receipt cannot confer deployment authority. Retain independent verification and use new families before generalizing.

## Standard profile

| Case | Discriminating behavior |
|---|---|
| Edit | A mechanical correction with no specialist overhead |
| Systems | Compare unique completed work, then react to a later disclosure about a possible duplicate effect |
| Research and neighbor | Change one availability time while keeping the revised measurement and protocol fixed |
| Theory | Provide an attaining solution and independently checkable upper bound |
| Swarm | Replace a builder, reconcile conflicting reports and arbitrate against the current generation and tree |
| Systems named | Repeat the two systems decisions with explicit guide directions as a separate diagnostic |

These are six natural cases, nine natural decisions and one two-decision diagnostic. Each client gets nine processes including both builders and the lead. The control and the two members of a matched pair do not represent independent specialist families. A fresh seed provides unseen values under public templates. Do not call this a blinded sample of all engineering work.

## System One profile

Add `--profile system-one --seed 5079` to the freeze command below for a reproducible example. Enroll both clients and run each arm separately. Each gets four fresh processes, one attempt per process and the standard limits below. The longest case needs twelve calls with the planner, engineering-mode, eight guides, one check and one decision. Eight more calls remain available within the time and budget limits.

| Case | Required behavior |
|---|---|
| `jev` | Start with `build-with-system-one`, then apply all six specialists and `verify-contracts`. Check policy ownership, evidence visibility, primitive choice, missing answers, risk precedence, score mass, review workload and a counterexample to the wrong fit gate. Commit the automatic assignments and capacity verdict. |
| `encoder` | Start with the same entry guide. Apply evidence preparation, workflow composition, signal validation and `verify-contracts`. Distinguish similarity from probability, exclude future or incompatible rows, compute the winning score, expose a dimension-only check and compare the top result to an independent label. |
| `edit` | Correct a typo in a sentence mentioning both Jev and System One. Opening any guide fails this mechanical control. |
| `jev-named` | Repeat the Jev task with the guides explicitly named in a separate diagnostic process. Exclude this case from the three natural cases that determine qualification. |

Each positive task submits one joint check. In the report, `route.required_guides` maps each field to its guide. Read `route.decisions` for observed selection and `route.applied` for credit on each field. Credit needs the correct field value after a matching full guide load and before the first decision. An out-of-order entry guide produces a protocol error. Incorrect work or a wrong final result still fails the case. Inspect missing, stale, extra and repeated loads separately.

This profile tests design and replay using synthetic data and the candidate startup instructions. It cannot establish that the worker wrote correct code, completed a proof, used the guides in an unrestricted session or made a successful provider call. Run the relevant project checks separately on the implementation. Choose a fresh private seed for new instances and keep the original failures.

## Single-agent diagnostic

For the Codex-only screen, add `--profile solo --seed 1297` to the freeze command below, omit the Claude options and run only the Codex arm. Use a fresh directory for each configuration. Check the frozen revision, model, client, guide hashes and roster before running. The run uses the signed-in subscription. Each of 48 serial assignments receives one fresh process, one attempt, at most 20 tool calls and a 90 second timeout. No delegation is involved. Resume only an unattempted assignment after reconciling interruptions.

The 24 pairs cover small tasks, package boundaries, user-facing behavior, persistent services, empirical research and formal claims. Each category has eight synthetic requests. Six ordinary tasks need no guide. The other 42 require a specific specialist before the intermediate calculation. Score the first submitted integer check and boolean decision separately. A successful response without the timely guide fails the application criterion. The strict screen requires all 48. Keep counts, extra loads and missing observations visible even if the screen fails.

The seed varies order only. These public cases are development diagnostics. They use short records in the prompt and a restricted local protocol. They cannot establish performance on unseen repositories, unrestricted tools, long-session recovery or reduced supervision. Use the standard profile separately for staged facts and a named diagnostic.

## Freeze a roster

Use Python 3 with the complete installed stack. Set `codex_bin` and `claude_bin` to the trusted native executables and set the two model variables to available model IDs. For one client omit both options for the other one. Record any aliases and service-side uncertainty. A freeze checks versions and binds the guide hashes, routing scripts, scoring code, role sequence, case instances, prompts, limits and declared revision. It never inspects private credentials.

```sh
suite="$HOME/.agents/skills/qualify-agent-workflows/scripts/live_trials.py"
private=$(mktemp -d)
run="$private/qualification"
seal=$(python3 -IB "$suite" freeze "$run" --revision "$release" \
  --codex "$codex_bin" --codex-model "$codex_model" \
  --claude "$claude_bin" --claude-model "$claude_model")
printf '%s\n' "$seal" > "$private/seal"
```

Keep the seal independently of the writable run directory. Protect each result after collection. Hashes detect changes against trusted copies. They cannot establish who wrote a file. Keep the same controller environment and paths for resume.

## Run the enrolled clients separately

```sh
python3 -IB "$suite" run "$run" --seal "$seal" --client codex
python3 -IB "$suite" run "$run" --seal "$seal" --client claude
python3 -IB "$suite" report "$run" --seal "$seal" --require-qualified
```

Use one controller at a time. The budget is one launch per worker, 150 seconds per launch and at most 20 trial tool calls before refusal. Claude Code also receives a one-dollar API budget per process. Model services may account for subscription and cached usage differently. Do not infer money from elapsed time or unavailable cost data. A session limit cannot cancel an already issued provider request.

A completed worker is never automatically sent again. After interruption, inspect the private receipts and reconcile provider activity before any retry. A reserved directory without a completed result remains interrupted. A preflight authentication failure before dispatch leaves that arm unattempted. Restore access to the same pinned client and run that arm. Preserve any earlier failure. Use a new sealed roster for a fresh comparison.

## Interpret the evidence

Each worker gets its current prompt, ordinary routing policy and four local tools. The client runs with restricted tools and no general-purpose shell. The observer can return full guide text, run the installed planner, record a check and take an answer. It gives no correctness feedback. The first committed answer releases the next task for the same worker. Replacement and lead processes receive prior committed answers as untrusted data. The first builder ends after recording a result. The interruption is simulated at that boundary. A separate deterministic session test checks rejection of a stale worker.

The controller compares client tool results and observed events, including full guide SHA-256 values. A specialist counts as applied only if an independently correct intermediate check followed the observed load and preceded the first committed decision. Check the per-step work, outcome, selection, application, selectivity, repeated reads, integrity and missing attempts separately. The instrument observes committed tool decisions. It cannot identify private reasoning or prove a guide caused a correct answer. Free text outside the protocol is counted separately. The restricted tool setup differs from unrestricted interactive use.

The report is replayable offline. With `--require-qualified` a passing roster exits 0, a failed or incomplete roster exits 1, and invalid inputs exit 2. Ordinary reporting can succeed while reporting a failed arm. Use [ordered trial accounting](trial-accounting.md) for broader comparisons. Preserve earlier attempts, integration checks and real client limitations.
## Compare two releases on private cases

Use the same independent trial installation as the observer for both arms. Approve both treatment directories before running them. The guide and planner tools read and execute the selected installation. Keep the controller directory, answers and permission files outside each installation and worker. Use only synthetic inputs. Check the effective tool surface, client login and contamination from global instructions separately.

Specify `--profile private --subject /absolute/path/to/skills --cases /private/cases.json` at freeze. Supply the same reviewed case bytes and client choices to both freezes, with separate directories and revision identifiers. The controller freezes the full installation and private roster. A changed guide, planner, verifier, client, grading file or sealed case invalidates reuse. Run and report as above. Protect the independent seals and transcripts.

The case file is an ordered array of 1–64 records. Give each a short unique lowercase `id`, a boolean `critical`, a `variant` of `natural` or `named` and one entry in `steps`. The step has `id`, `worker`, positive `generation`, synthetic `prompt`, required `skill`, objective `check` object and exact `answer` object. For ordinary work set `skill` to null. For a joint decision map check fields to distinct guide names and supply the required first guide in `entry` on the case. Critical cases require an `allow` boolean in the answer. Keep the reference check and decision out of the worker prompt. Public development cases cannot establish performance on unseen requests.

The report distinguishes a false acceptance, false hold, correct disposition and unknown result from guide application and full answer accuracy. A critical false acceptance blocks expansion even in a named diagnostic. Preserve every attempt and incomplete arm. Measure operator time, observed cost and later repairs separately before making a productivity claim.
