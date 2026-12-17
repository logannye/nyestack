# NyeStack

Hi, I’m Logan Nye. I built **NyeStack** to make it easier to be the one person steering a team of coding agents. If one agent builds an export API and another adds the Download button, I want someone to click that button, open the file, and check that the rows match what’s on screen.

NyeStack is a collection of 213 skills. Each skill is a short Markdown guide your coding agent can follow in your project. Some help you work through a design before writing code. Others help agents divide up the work, test the pieces together, or bring you a decision that needs your judgment. You can use them with a single agent, too.

**Start with `engineering-mode`.** In Codex, use `$engineering-mode`. In Claude Code, use `/engineering-mode`. Describe the feature and how you’ll know it works. For example, in Codex you could write the following.

```text
$engineering-mode Add CSV export to the dashboard. Download the file
from the page and check that it contains the rows shown by the current filter.
```

`engineering-mode` picks the skills that fit the job. When you already know what you need, you can go straight to a specialist. For example, ask `$verify-journey` to check an export someone has already built.

## Make a result reusable

An agent can prove a capacity rule in Lean, then another can import that exact theorem to prove a batch operation. A third can check whether the shipped adapter behaves as the proof assumes. Keep the counterexample that fails at exact capacity alongside the successful proof. Changing the adapter reopens the implementation check even if the theorem still holds.

Use the [evidence store](skills/engineering-mode/references/knowledge.md) to save the claim, assumptions, bytes and independent replay. [Inspect your actual project](skills/engineering-mode/references/project-adoption.md) to see uncovered changes and enforce checks at the private artifact registry. [Run the examples](examples/verification/README.md) to see the difference between a theorem, a checked instance, an observation and a signed judgment. Every skill has an output contract. Any claim outside its checked scope stays open.

## Use one Codex agent across projects

After installing the library, preview the [personal instructions](docs/required-skills.md). Use the following commands to manage Codex alone. Review the preview before applying. Start a fresh session afterward.

```sh
scripts="$HOME/.agents/skills/engineering-mode/scripts"
python3 -IB "$scripts/adopt.py" preview --personal --codex-only
python3 -IB "$scripts/adopt.py" apply --personal --codex-only
python3 -IB "$scripts/adopt.py" check --personal --codex-only
python3 -IB "$scripts/route.py" catalog
```

Ask a normal question like “Could an older app still open these exports?” The [single-agent walkthrough](skills/engineering-mode/references/decision-routing.md#one-codex-agent) shows how to go from a suggestion to a full procedure, use the bundled checkers and tell when a claim must stay open. For a long investigation, [save the next check and track its inputs](skills/engineering-mode/references/route-sessions.md#resume-one-agents-work). Use the [48-case diagnostic](skills/qualify-agent-workflows/references/live-qualification.md#single-agent-diagnostic) to test one Codex configuration at a time.

## Let the agent discover the right skills

Adopt the [shared project or personal instructions](docs/required-skills.md) to use ordinary requests. Ask “Which build should we keep based on these timings?” and the agent can go straight to `measure-performance`. If the question is how many requests the current service can sustain, use `map-service-capacity`. If you need to decide whether search and index rebuilds should share a worker pool, use `architect-systems`. To check whether a rebuild can overwrite newer data, use `engineer-databases`. If users are already exposed and the decision is whether to expand the rollout, use `evaluate-canary`. Proofreading a sentence about throughput needs none of these.

For a product experience, try “Make it easier to compare three takes without losing my place in the editor.” `design-user-experience` works from the task, content and character of the product. It might keep the three frames and their timings in view while moving production notes into details. Ask it to inspect the result with a long title and return from details using only the keyboard. For a direct request, use `$design-user-experience` in Codex or `/design-user-experience` in Claude Code.

The agent checks again after reading the files. A lost acknowledgment and an outdated merge check in the same report call for two decisions. The [specialist index](skills/engineering-mode/references/skill-routes.json) describes the evidence each needs. For managed workers, the [launcher](docs/required-skills.md#at-worker-dispatch) supplies required guides with the assignment. Use [routing tests](tests/routing/README.md) to see what the client listed, which guides the agent actually read in time, and whether it reached the right conclusion.

NyeStack's protected `main` separately checks the required evidence on the actual combined revision. Other repositories need to adopt their own policy and merge checks. To enable the personal instructions after a global install, run:

```sh
adopt="$HOME/.agents/skills/engineering-mode/scripts/adopt.py"
python3 "$adopt" preview --personal
python3 "$adopt" apply --personal
python3 "$adopt" check --personal
```

Repeat these steps after upgrading an existing instruction block. For project adoption use `--root .` in that project. Start a fresh session to test the result.

### Connect formal results across projects

The [Research Atlas procedure](skills/engineering-mode/references/knowledge.md#connect-formal-work-to-the-private-research-atlas) covers computational and scientific research across clients, including all formalizations. Keep machine-readable, reproducible evidence. Consult prior results, check compatibility in the consuming project and register new outcomes with evidence. Configure a private owner-controlled Atlas separately. Personal adoption installs the rule. It does not provision a database, copy private research or grant permission to rely on a discovered record.

### Find the right guides for a mixed request

The [decision planner](skills/engineering-mode/references/decision-routing.md) can explain which guides are required and suggest others to inspect. Each suggestion gives a reason to consider it and a nearby case that belongs elsewhere. Confirm the facts before assigning work.

```sh
router="$HOME/.agents/skills/engineering-mode/scripts/route.py"
python3 -IB "$router" plan --query "Can we reuse cached training features for a historical forecast?"
python3 -IB "$router" plan --fact historical-prediction --fact derived-claim --json
```

The second command puts the prediction cutoff check before the cache check. Adding a measurement or release decision requires separate evidence. See [worker dispatch](docs/required-skills.md#at-worker-dispatch) for handing off a confirmed plan.

### Resume work across agents

A [routing session](skills/engineering-mode/references/route-sessions.md) tracks the decisions that still need work, who owns each one and what a reviewer observed. After a worker stops, the controller can revoke the assignment, reopen dependent decisions and retain unrelated reviews. Refresh the session on new facts or a change of stage. Check the combined candidate independently before accepting it.

### Qualify a routing change

Run `python3 -IB tests/routing/evaluate.py coverage` to find specialists missing from the public exercises. The [ordered trials](tests/routing/README.md#qualify-a-routing-change) check who used which guide, what was known at the time and what the worker actually decided. The forecast exercise pairs identical engineering results with two different information cutoffs. The [paired ledger](skills/qualify-agent-workflows/references/trial-accounting.md#compare-ordered-trials) preserves earlier failures and unattempted assignments. Public fixtures exercise the grader. Use unseen cases in fresh sessions for a delegation decision.

### Run a live qualification

The [live qualification suite](skills/qualify-agent-workflows/references/live-qualification.md) runs fresh, restricted Codex and Claude Code workers on the same synthetic decisions. It observes which full guides arrived before the first check, scores intermediate work and final answers separately, and retains interrupted and unattempted work. The named diagnostic stays separate from natural discovery. The repository tests use offline fixtures. Starting live workers requires an explicit run.

## Coordinate a shared change

Suppose two agents change a queue event from cents to dollars. The new writer and reader agree. A rollback reader still expects cents and defaults to zero. Testing only the newest pair would miss a lost payment amount.

1. Agree on the field and units using `design-interface`. Use `assess-impact` to list which writers, queued records and rollback readers can meet.
2. With `coordinate-workers`, give each worker its own scope, checks and share of any common budget. Reserve enough to check the combined result. Open a neighboring guide when its decision arises.
3. Give one integration owner the shared promise. With `compose-guarantees`, replay an order for 12.34 through every supported path and verify that the recipient sees 1,234 cents exactly once. Include a legitimate zero. A missing reader check stays open.
4. Carry outstanding obligations into [the handoff](docs/required-skills.md#carry-the-assignment-through-acceptance). Check the combined revision with `gate-integration`. A guide delivery receipt identifies what the worker received. The recipient readback establishes what happened.

The [cross-skill audit](docs/stack-audit.md) records the reproduced failures, scope and regression checks.

## Give workers a fix at the point of failure

For changed shipped source, use [enforce-lint-rules](skills/enforce-lint-rules/SKILL.md) and run the repository's applicable checks as you edit. If every author needs the same warning, turn the checkable part into a rule. Its error should identify the rule and location, explain what could break, suggest a safe fix and show how to rerun it. Verify that it rejects the defect and permits a legitimate neighbor, then require it on the combined revision. Move longer design rationale to decision records or developer docs. Preserve legal notices, directives and required API documentation. See the [working command and migration instructions](docs/required-skills.md#run-actionable-source-checks-while-editing).

## Verify the code agents will ship

Start with one promise a caller can observe. For a CSV export, drive the real Download command and independently compare the resulting rows with the selected filter. Challenge the observer with an empty file accompanied by a success message, and a correct export whose columns appear in another permitted order. [Verify a journey](skills/verify-journey/SKILL.md) shows how to record the entry point, expected effect, and ways the check can be fooled.

| When the change affects | Required evidence to configure for that promise |
|---|---|
| Ownership, ordering or retries | A [protocol model](skills/verify-protocol/SKILL.md) for the forbidden history and a replay against the actual adapter. Record model bounds and fairness assumptions. |
| A critical decision with a mathematical specification | A [checked theorem](skills/verify-contracts/SKILL.md), its assumptions, and evidence connecting the checked function to the one that ships. |
| Two changes that can interact | A fresh [integration decision](skills/gate-integration/SKILL.md) on the combined code **and** current check list. Adding an obligation invalidates the old decision even on identical code. |
| An artifact or live cohort | [Release qualification](skills/qualify-release/SKILL.md) for the exact bytes. Use authorized runtime observation for environmental assumptions, with a response when the signal is missing. |

**Use the installed gate.** `engineering-mode` includes a [verification planner and receipt checker](skills/engineering-mode/references/verification-gate.md). An enrolled repository commits a trusted guarantee manifest. The controller supplies the exact base, head, candidate, target and current assignment. It can add an obligation even when the file paths did not change. The gate reports which skills and checks apply and holds missing, failed, unknown or stale evidence. The controller must independently obtain the observations. A worker's self-issued JSON cannot establish who ran a check. A global install makes the tool available. Each repository controls its merge and release enforcement.

```sh
gate="$HOME/.agents/skills/engineering-mode/scripts/verification_gate.py"
python3 -I -B "$gate" plan --help
python3 -I -B "$gate" verify --help
```

**Try it after installing.** The [settings quickstart](skills/engineering-mode/references/verification-quickstart.md) runs from any directory with Git and Python 3.10+. It creates a temporary repository and shows three decisions. Missing evidence holds the change. An independent readback earns a pass. Adding a required check on the same commit makes the old result stale.

```sh
python3 -I -B "$HOME/.agents/skills/engineering-mode/scripts/try_gate.py"
```

**Try three changes together.** With both `engineering-mode` and `compose-guarantees` installed, [check a startup dependency cycle](skills/engineering-mode/references/verification-gate.md#try-a-combined-change). Every pair of edits permits startup. The three edits together leave every service waiting.

```sh
python3 -I -B "$HOME/.agents/skills/engineering-mode/scripts/try_composition.py"
```

**Try the ten systems checks.** Each [specialist](#check-low-level-behavior) includes an executable example with a correct and a defective observation. The installed rehearsal checks both outcomes. To use these checks on your code, follow the [systems enrollment guide](skills/compose-guarantees/references/systems.md) and connect an independent observer.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py"
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" design-algorithms --inputs
```

**Check a refreshed dataset.** A clean rebuild can agree with an incremental view when both missed the same correction. Use the [combined check](skills/compose-guarantees/references/systems.md#check-a-derived-view) to reconcile one observed feed against the original inventory and check its publications.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" derived-view --inputs
```

**Try it in this repository.** From a clean Git checkout of NyeStack, run the command below with Python 3.10+ and Git. It exercises the real CLI against a faulty committed change, a local repair, the submitted repair and stale evidence. The same suite runs the model, storage, scheduling and packaging exercises. Hosted Linux additionally runs the [pinned Lean and TLC checks](examples/verification/formal/README.md) and compares 104 cases from the actual Python decision with Lean. Duplicate and extra receipts are two documented cases where the production gate is stricter.

```sh
python3 -B examples/verification/verify.py
```

When adding a skill or resource, follow the [capability contribution procedure](docs/capabilities.md). It defines the consumer, the evidence and a control that must fail before a new output can be trusted. [Target replay](docs/target-replay.md) covers named compiled declarations and bounded model outcomes.

NyeStack's [enrolled guarantees](.nyestack/guarantees.json) cover Python diagnostics and [source coverage](.nyestack/contracts.json). On a matching change, the protected job inspects the combined tree with code from the trusted base. It checks the full Python inventory in `skills/` and `examples/`, its total byte budget and the policy assignments for shipped files. An unclassified format blocks the merge. The package and formal jobs run candidate content with read-only permissions. Other repositories can use the same [adoption guide](docs/required-skills.md#enroll-a-verifiable-promise).

The [verification design and runnable evidence](examples/verification/README.md) cover shared work, stale decisions, and capacity limits. The distributed scheduler and rollout service remain designs. The [Rosalind comparison](docs/rosalind-pilot.md) reports what two stack versions actually achieved on the same six handoffs.

The design history includes [fleet skill selection](docs/history/fleet-strategy.md), [routing and adoption](docs/history/skill-routing-proposal.md), and the [initial verification proposal](docs/history/verification-design.md). Their observations apply to the linked historical revisions.

## Install

The skills CLI requires Node.js 22.20 or later and Git. Choose a personal install to use NyeStack across projects, or a project install to share a reproducible selection with a team.

### Install globally for Codex and Claude Code

Run this once to install all 213 skills for both agents. Rerun it to update the collection from GitHub.

```sh
npx --yes skills@1.10.0 add logannye/nyestack --global --agent codex claude-code --skill '*' --yes
```

List each global installation with the same CLI. Other personal skills can also appear in these lists.

```sh
npx --yes skills@1.10.0 list --global --agent codex
npx --yes skills@1.10.0 list --global --agent claude-code
```

Start a **new chat** to load the updated catalog. In Codex, type `$` and search for `qualify-agent-workflows`. In Claude Code, type `/partition-failures` to find the new command. If a client shows an older version, check for a project-local or manually installed copy with the same name before replacing it.

### Install in one project

From the project root, install for the agents your team uses. To install fewer skills, replace `'*'` with names such as `verify-journey verify-contracts`. To use just one agent, pass only its identifier after `--agent`.

```sh
npx --yes skills@1.10.0 add logannye/nyestack --agent codex claude-code --skill '*' --yes
npx --yes skills@1.10.0 list --agent codex
npx --yes skills@1.10.0 list --agent claude-code
```

For a reproducible project install, commit the generated `skills-lock.json`. In a fresh checkout, restore the locked versions with the same CLI.

```sh
npx --yes skills@1.10.0 install --agent codex claude-code --frozen-lockfile
```

To preview the repository before installing, run `npx --yes skills@1.10.0 add logannye/nyestack --list`. Each skill is also available as a standalone directory under `skills/`. [Skills CLI documentation](https://github.com/vercel-labs/skills) · [Agent Skills specification](https://agentskills.io/specification)

## Use

Open the target project in your agent. The examples below use Codex’s `$skill-name` syntax. In Claude Code, invoke the same skills as `/skill-name`. Include the outcome you want and any boundary that matters, such as “review only” or “stop before deployment.”

```text
$engineering-mode Add CSV import to the admin API. Design the interface,
implement it, and verify a complete import through the public API.

$coordinate-workers Split the export change across the API and UI.
Give one worker ownership of the integrated acceptance run.

$architect-systems Our search and rebuild jobs share workers and one storage
writer. Should we separate them? Trace both paths, explain where the work
would queue after the change and propose the smallest test that could
change your recommendation. Review only.

$engineer-databases Our importer is backfilling prices while users edit them.
Trace both writers. Show how a stale batch could overwrite a newer price
and how to prevent that. Use synthetic rows only.

$design-rust-systems Should our import worker decode batches in Rust?
Compare it with improving the current implementation. Estimate the CPU and
memory budget, preserve error behavior, and propose a production acceptance test.

$engineering-mode Design a Jev workflow that matches a library request to
an archive entry. Allow an unmatched request, keep permissions in code,
and show how we would evaluate costly misroutes before enabling it.

$compose-guarantees Three services each start once their dependencies are
ready. Check the combined startup configuration, show how it can stall
and give each owner a contract that prevents the stall.

$verify-contracts Verify that retrying a completed import with the same key
cannot create another batch. Distinguish proved behavior from test coverage.

$gate-integration Check the combined client and server changes. Can a client
still retry after the server has forgotten the idempotency key?

$enforce-lint-rules Review our import worker. We keep reminding authors
that a bare exception handler can swallow an interruption. Show me the failing
and allowed cases, the diagnostic a worker sees, and the command it can rerun.

$audit-assessment-blueprints Check our support-agent release benchmark.
Do the cases we actually run cover multilingual cancellations as intended?

$recover-disk-space The build reported “No space left on device.” Check whether
recent Cargo outputs or downloads account for it, reclaim released artifacts
on the affected volume, and tell me how much space the next attempt will have.

$founder-brief Summarize the API and UI workstreams. Identify any decision
they need from me, the options, and which releases those options affect.
```

Each skill is a Markdown instruction file. Your agent supplies the execution tools and uses the target repository’s commands and permissions. A proof needs a stated property, an appropriate verifier, and evidence linking it to the code. A release needs evidence for the integration revision and the release stage you asked about.

If you're starting a high-stakes feature, try `map-guarantees` first. Say what a customer should always be able to count on and find the code paths that could break that promise. When two agents change those paths, use `check-refinement` to see whether their versions still work together. Use [compose-guarantees](skills/compose-guarantees/references/contracts.md) when the product depends on several local promises holding together. At release time, `qualify-release` helps you answer a different question. Does the evidence still apply to the exact package and configuration you're about to ship?

For teams increasing agent concurrency, the [agent throughput guide](docs/agent-throughput.md) explains the Grok Bot practices, shows how to apply them to one feature, and gives a pilot for measuring first-pass acceptance and escaped defects.

## Try a bounded comparison

```text
$measure-performance We have two tuning attempts and one confirmation run.
Check completed requests at the same load and keep peak memory under 512 MiB.
Keep the original build for comparison. Stop if the harness misses a known slowdown.

$prevent-recurrence Review the last 20 fixes in the import service.
Which promises failed more than once? Count separate incidents, find the example
people copied and recommend a check that still lets legitimate migrations through.
Review only.
```

When you change a guide, use the [native routing exercises](tests/routing/README.md) to check which skills an agent opened before each decision. Score the answer separately. The [paired trial command](skills/qualify-agent-workflows/references/trial-accounting.md#compare-a-changed-skill-on-the-same-tasks) keeps missed assignments, retries and incorrect approvals visible across revisions.

## Running an agent fleet

Start with one recurring job you already supervise. Ask what the next worker can do unaided, which result the consumer can verify, and what still needs your decision.

```text
$qualify-agent-workflows Evaluate our skill-distribution workflow. Use the native
client inventories as the acceptance check. Include a successful installer run
with a missing client entry and a legitimate alternate install layout. Keep
publishing disabled. Tell me which tasks still need supervision.

$allocate-work We have four candidate improvements, two writers, and one hour
of review this week. Select the outcomes we can finish and explain what can wait.

$partition-failures Several workers are debugging the same end-to-end failure.
Use the last known-good build to find separately reproducible faults. Keep an
interacting pair with one owner and rerun the combined case.

$evaluate-canary Compare the candidate with the concurrent control for large
accounts. Recommend whether to expand, hold, or recover. Analysis only.
```

The [fleet guide](docs/fleet-guide.md) follows a search service from a disputed requirement through isolated workspaces, capacity testing, canary evaluation and recovery. Each skill also works on its own. Installing a skill grants no access to a repository, cloud account, or production system.

## Skill directory

### Design the change

| Skill | Use it to |
|---|---|
| [engineering-mode](skills/engineering-mode/SKILL.md) | Route an engineering request and verify that it reached the requested delivery stage. |
| [architect-systems](skills/architect-systems/SKILL.md) | Decide where work runs, waits and commits. Find the first constraint, predict the next one and explain when to revisit the design. |
| [engineer-databases](skills/engineer-databases/SKILL.md) | Check what a database promises its callers. Choose a model, verify query results and costs, and plan a migration or recovery that preserves accepted writes. |
| [design-user-experience](skills/design-user-experience/SKILL.md) | Shape what people notice, understand and can do. Refine the layout, language, interaction and recovery in the actual product. |
| [design-interface](skills/design-interface/SKILL.md) | Compare APIs from a caller’s perspective, including ownership and recovery. |
| [enforce-architecture](skills/enforce-architecture/SKILL.md) | Make a dependency or ownership boundary executable and test that legitimate paths still work. |
| [model-domain](skills/model-domain/SKILL.md) | Represent valid states and transitions while preserving unusual legal cases. |
| [validate-boundaries](skills/validate-boundaries/SKILL.md) | Give adapters consistent semantics for missing values, units, and versions. |
| [validate-workflow](skills/validate-workflow/SKILL.md) | Observe whether a new user can succeed and recover from a common error. |
| [compare-designs](skills/compare-designs/SKILL.md) | Compare candidates with the incumbent under the same rubric and budget. |
| [design-rust-systems](skills/design-rust-systems/SKILL.md) | Decide where Rust belongs, define ownership and resource bounds, and check the component under production load. |

### Conduct scientific research

Use the [research guide](skills/engineering-mode/references/research.md) for a mixed project. Choose the skills needed for the current decision. For example, ask “Does this model win because of the new objective or because it received twice as many attempts?” A research design can end with a decisive proposed experiment.

| Skill | Use it to |
|---|---|
| [frame-research-questions](skills/frame-research-questions/SKILL.md) | Turn a puzzling observation into rival predictions and a decisive question. |
| [map-prior-art](skills/map-prior-art/SKILL.md) | Find the closest precedent and test whether a proposed contribution is distinct. |
| [invent-computational-methods](skills/invent-computational-methods/SKILL.md) | Invent methods by changing what information, computation or structure is available. |
| [develop-mathematical-theory](skills/develop-mathematical-theory/SKILL.md) | Develop conjectures, prove implications and test the necessity of assumptions. |
| [design-research-studies](skills/design-research-studies/SKILL.md) | Design controls, interventions and an analysis that distinguish rival hypotheses. |
| [audit-data-exposure](skills/audit-data-exposure/SKILL.md) | Detect leakage across related data, model selection and feedback to researchers. |
| [challenge-baselines](skills/challenge-baselines/SKILL.md) | Test whether a strong, fairly tuned rival can explain an apparent gain. |
| [run-experiment-campaigns](skills/run-experiment-campaigns/SKILL.md) | Account for experiments, retries, resources and shared feedback across agents. |
| [analyze-research-evidence](skills/analyze-research-evidence/SKILL.md) | Estimate the effect, its uncertainty and the limits of generalization. |
| [reproduce-research](skills/reproduce-research/SKILL.md) | Distinguish regenerating a plot from independently reproducing a finding. |
| [audit-paper-claims](skills/audit-paper-claims/SKILL.md) | Trace manuscript statements to their evidence and reopen those affected by changes. |

To try the [claim audit](skills/audit-paper-claims/references/records.md) in a checkout, run

```sh
cd skills/audit-paper-claims
python3 -IB scripts/check_research.py check examples/study.json examples/review.json
```

On four synthetic cases, case-weighted accuracy rises by 1/4 while equal-group accuracy falls by 1/6. The reviewed claim uses the latter. A change to its inputs reopens the dependent abstract. A separate mathematical argument has its own evidence.

### Review and publish research

| Skill | Use it to |
|---|---|
| [review-research-ethics](skills/review-research-ethics/SKILL.md) | Decide which study uses are supported and what needs oversight. |
| [challenge-research](skills/challenge-research/SKILL.md) | Give an independent scientific critique, test objections and find stronger alternatives. |
| [write-research-papers](skills/write-research-papers/SKILL.md) | Build a manuscript around the evidence and its limits. |
| [prepare-research-submissions](skills/prepare-research-submissions/SKILL.md) | Inspect the exact paper, supplements and responses for a venue and phase. |

Keep the [review history](skills/audit-paper-claims/references/history.md) with the claim audit. Try a missing reviewer report, a narrowed statement and a withdrawn claim. A reopened result should block its abstract while a separately supported lemma stays current.

### Investigate machine learning results

| Skill | Use it to |
|---|---|
| [study-training-dynamics](skills/study-training-dynamics/SKILL.md) | Check the implemented objective and distinguish optimizer effects from changes in the training procedure. |
| [test-scaling-laws](skills/test-scaling-laws/SKILL.md) | Challenge extrapolations with rival fits and a larger reserved scale. |
| [test-model-mechanisms](skills/test-model-mechanisms/SKILL.md) | Test explanations of learned behavior through interventions on internal representations. |
| [validate-benchmarks](skills/validate-benchmarks/SKILL.md) | Challenge shortcuts, grader errors and fragile rankings. |
| [evaluate-reasoning-agents](skills/evaluate-reasoning-agents/SKILL.md) | Separate the effects of reasoning, tool access, search and answer selection. |

In the [agent evaluation example](skills/evaluate-reasoning-agents/references/replay.md), the judge gives twice as much credit after a model and scaffold change. The number of correct answers delivered stays the same. From the repository root, replay the original attempts with

```sh
cd skills/evaluate-reasoning-agents
python3 -IB scripts/replay.py examples/plan.json examples/runs.json
```

### Choose and evaluate learning methods

| Skill | Use it to |
|---|---|
| [design-representations](skills/design-representations/SKILL.md) | Test what an embedding, symmetry or pooling choice preserves. |
| [identify-causal-effects](skills/identify-causal-effects/SKILL.md) | Identify a causal effect or bound what remains unknown. |
| [evaluate-sequential-decisions](skills/evaluate-sequential-decisions/SKILL.md) | Check feedback, policy value and unsupported actions. |
| [study-generative-models](skills/study-generative-models/SKILL.md) | Separate sample quality, coverage, conditioning and selection. |
| [study-post-training](skills/study-post-training/SKILL.md) | Check supervised tuning, preferences and reward overoptimization. |
| [stress-test-generalization](skills/stress-test-generalization/SKILL.md) | Test distribution shifts, adaptation and limits of transfer. |
| [study-data-value](skills/study-data-value/SKILL.md) | Measure the marginal contribution of data at a fixed budget. |
| [validate-scientific-ml](skills/validate-scientific-ml/SKILL.md) | Test learned dynamics, inverse problems and physical validity. |

Each of these eight guides includes a standalone Python example. Run `python3 -IB scripts/example.py` from its directory. For example, from the repository root try

```sh
python3 -IB skills/identify-causal-effects/scripts/example.py
python3 -IB skills/evaluate-sequential-decisions/scripts/example.py
```

In the first study, experience affects who sees a hint. The observed difference and the effect under conditional random assignment have opposite signs. In the second, one action was never taken after a warning. The example computes how much that missing outcome could change the decision.

For a learned solver with uncertain reference densities, the [mass balance checker](skills/validate-scientific-ml/references/balance.md) computes exact bounds and returns a worst-case state.

### Work on a mathematical problem

Start with [one mathematical decision](skills/engineering-mode/references/mathematics.md). For example, ask “I have a construction at five vertices and an obstruction at seven. What remains to prove the exact Ramsey number?” Give a single agent the missing step. If several agents join, keep one target, share common lemmas and check the final implication separately.

From the repository root, try the read-only planner. It lists the five-cycle witness once even though two upper-bound arguments need it. Add `--lanes 3` to partition the same jobs. The [snapshot walkthrough](skills/plan-proof-reductions/references/plan.md) explains how to return work, keep a failed route and resume.

```sh
python3 -IB skills/plan-proof-reductions/scripts/plan.py skills/plan-proof-reductions/examples/ramsey.json
```

#### Mathematical research

| Skill | When to use it |
|---|---|
| [resolve-problem-status](skills/resolve-problem-status/SKILL.md) | Reconcile formulations, reported solutions and the exact remaining open cases. |
| [explain-proofs](skills/explain-proofs/SKILL.md) | Explain why an existing proof works and what its key ideas reveal. |
| [plan-proof-reductions](skills/plan-proof-reductions/SKILL.md) | Show which sets of intermediate lemmas suffice to prove a target. |
| [map-formal-prerequisites](skills/map-formal-prerequisites/SKILL.md) | Locate the first missing definition, import or adapter for a theorem. |
| [synthesize-auxiliary-lemmas](skills/synthesize-auxiliary-lemmas/SKILL.md) | Invent an intermediate claim that repairs a blocked inference. |
| [transfer-proof-methods](skills/transfer-proof-methods/SKILL.md) | Transport a proof technique across domains and isolate its first obstruction. |
| [search-formal-proofs](skills/search-formal-proofs/SKILL.md) | Construct a replayable proof term for a fixed formal goal within a budget. |
| [lift-computational-certificates](skills/lift-computational-certificates/SKILL.md) | Prove that a computation certifies the original mathematical claim. |

#### Finite structures and games

| Skill | When to use it |
|---|---|
| [justify-symmetry-reductions](skills/justify-symmetry-reductions/SKILL.md) | Justify a symmetry quotient and recover labeled counts. |
| [prove-extremal-bounds](skills/prove-extremal-bounds/SKILL.md) | Match a construction to a universal obstruction for a sharp extremal bound. |
| [analyze-minimal-counterexamples](skills/analyze-minimal-counterexamples/SKILL.md) | Justify minimality and extend a reduced solution to the original object. |
| [certify-game-strategies](skills/certify-game-strategies/SKILL.md) | Certify a strategy against every legal reply with the right information. |

#### Number theory

| Skill | When to use it |
|---|---|
| [prove-arithmetic-reductions](skills/prove-arithmetic-reductions/SKILL.md) | Prove a divisibility, congruence or descent reduction on integers. |
| [analyze-local-global-obstructions](skills/analyze-local-global-obstructions/SKILL.md) | Audit local obstructions and lifts to global rational or integral points. |
| [bound-arithmetic-sums](skills/bound-arithmetic-sums/SKILL.md) | Control main terms, cancellation and errors in arithmetic sums. |
| [bound-diophantine-approximation](skills/bound-diophantine-approximation/SKILL.md) | Test whether approximation quality yields irrationality or transcendence. |
| [audit-sieve-arguments](skills/audit-sieve-arguments/SKILL.md) | Decide what a sieve estimate implies about primes or surviving integers. |

#### Algebra and geometry

| Skill | When to use it |
|---|---|
| [compare-algebraic-structures](skills/compare-algebraic-structures/SKILL.md) | Verify morphisms, presentations and equivalences of algebraic structures. |
| [decompose-representations](skills/decompose-representations/SKILL.md) | Decompose an action into representations over the specified field. |
| [analyze-geometric-fibers](skills/analyze-geometric-fibers/SKILL.md) | Check how a geometric property behaves under specialization. |
| [trace-homological-arguments](skills/trace-homological-arguments/SKILL.md) | Trace homology, differentials and unresolved extensions through a diagram. |
| [certify-geometric-realizations](skills/certify-geometric-realizations/SKILL.md) | Certify simultaneous coordinates, distances and boundary constraints. |
| [verify-topological-invariants](skills/verify-topological-invariants/SKILL.md) | Prove invariance and determine what an invariant can distinguish. |

#### Analysis and dynamics

| Skill | When to use it |
|---|---|
| [justify-analytic-transforms](skills/justify-analytic-transforms/SKILL.md) | Justify analytic exchanges, domain changes and remainder terms. |
| [prove-regularity-estimates](skills/prove-regularity-estimates/SKILL.md) | Prove a regularity estimate or audit continuation of a solution. |
| [analyze-orbits-and-recurrence](skills/analyze-orbits-and-recurrence/SKILL.md) | Determine which orbits, exceptional sets and return times a dynamical argument covers. |
| [prove-probabilistic-bounds](skills/prove-probabilistic-bounds/SKILL.md) | Prove probability inequalities under explicit dependence assumptions. |

#### Logic and foundations

| Skill | When to use it |
|---|---|
| [analyze-definability](skills/analyze-definability/SKILL.md) | Check definability and transfer in a fixed language and model class. |
| [verify-relative-consistency](skills/verify-relative-consistency/SKILL.md) | Check a relative consistency or independence argument in its stated metatheory. |
| [prove-decidability-reductions](skills/prove-decidability-reductions/SKILL.md) | Verify an effective decision procedure or undecidability reduction. |

### Theoretical computer science

Start with the [computer science guide](skills/engineering-mode/references/computer-science.md). It covers ten specialist decisions and six worked extensions on reduction chains, finite cutoffs, geometric construction cost, effective arithmetic, normalization and quantum computation.

From the source checkout, try a question and resume an investigation. The saved example rules out one approach to a reset-word bound. The remaining job is to construct a potential. The general conjecture remains unresolved in the example.

```sh
python3 -IB skills/engineering-mode/scripts/route.py plan --query "Does a proof of P ≠ NP relativize?"
sample=skills/analyze-automata-and-words/examples
python3 -IB skills/plan-proof-reductions/scripts/plan.py "$sample/reset.json" --records "$sample/reviewed.json"
```

#### Models and algorithm analysis

| Skill | When to use it |
|---|---|
| [verify-model-simulations](skills/verify-model-simulations/SKILL.md) | Transfer an algorithm to another machine and prove its overhead. |
| [derive-amortized-bounds](skills/derive-amortized-bounds/SKILL.md) | Account for a sequence of operations, restarts and comparator costs. |
| [verify-algebraic-algorithms](skills/verify-algebraic-algorithms/SKILL.md) | Turn a finite identity or degeneration into a recursive cost bound. |

#### Structure and explicit constructions

| Skill | When to use it |
|---|---|
| [analyze-automata-and-words](skills/analyze-automata-and-words/SKILL.md) | Prove a word, state or synchronization bound. |
| [derive-graph-decompositions](skills/derive-graph-decompositions/SKILL.md) | Find or exclude a structural witness and reconstruct a solution. |
| [construct-derandomizations](skills/construct-derandomizations/SKILL.md) | Build and charge for deterministic hitting sets or generators. |

#### Lower bounds and reductions

| Skill | When to use it |
|---|---|
| [audit-proof-barriers](skills/audit-proof-barriers/SKILL.md) | Check whether a limitation theorem applies to a proof method. |
| [prove-circuit-lower-bounds](skills/prove-circuit-lower-bounds/SKILL.md) | Establish a bound for every competitor in the stated gate class. |
| [prove-communication-bounds](skills/prove-communication-bounds/SKILL.md) | Bound the communication needed to compute on separate inputs. |
| [verify-cryptographic-reductions](skills/verify-cryptographic-reductions/SKILL.md) | Check theoretical implications between security games and track success loss. |

### Physics research

Start with the [physics guide](skills/engineering-mode/references/physics.md) for a single decision or a shared research question. Reproduce the survey and kinetic examples, check a [semidefinite bound](skills/certify-optimization/references/semidefinite.md) or test a [physical duality](skills/compare-algebraic-structures/references/physical-duality.md). The planner can assign a guide for a confirmed fact and order the other requested checks.

#### Measurement and sampling

| Skill | Use it to |
|---|---|
| [validate-observation-models](skills/validate-observation-models/SKILL.md) | Predict recorded counts or likelihoods under exposure, censoring and selection. |
| [bound-inverse-problems](skills/bound-inverse-problems/SKILL.md) | Bound a source property over all states compatible with noisy observations. |
| [test-measurement-consistency](skills/test-measurement-consistency/SKILL.md) | Compare measurements of the same estimand with shared errors and correlated nuisances. |
| [validate-ensemble-sampling](skills/validate-ensemble-sampling/SKILL.md) | Test whether finite sampling represents the target equilibrium ensemble across sectors. |
| [validate-rare-event-rates](skills/validate-rare-event-rates/SKILL.md) | Recover a physical transition rate or first passage law from biased path ensembles. |

#### Quantum operations and states

| Skill | Use it to |
|---|---|
| [verify-quantum-channels](skills/verify-quantum-channels/SKILL.md) | Test complete positivity and trace constraints with an entangled reference. |
| [analyze-open-quantum-dynamics](skills/analyze-open-quantum-dynamics/SKILL.md) | Check whether time-indexed channels support a proposed generator, memory law or divisibility claim. |
| [verify-quantum-error-correction](skills/verify-quantum-error-correction/SKILL.md) | Check recovery of logical states under a specified code, noise law and decoder. |
| [bound-many-body-truncation](skills/bound-many-body-truncation/SKILL.md) | Bound observable and energy errors from discarded many-body states. |

#### Symmetries and interactions

| Skill | Use it to |
|---|---|
| [verify-gauge-reductions](skills/verify-gauge-reductions/SKILL.md) | Check constraints, gauge fixing, residual actions and physical boundary charges. |
| [audit-quantum-symmetries](skills/audit-quantum-symmetries/SKILL.md) | Audit whether a classical symmetry survives quantization and supports the claimed selection rule. |
| [match-effective-theories](skills/match-effective-theories/SKILL.md) | Match effective theories in a common regime with a controlled expansion. |
| [analyze-scattering-amplitudes](skills/analyze-scattering-amplitudes/SKILL.md) | Distinguish threshold effects from resonance poles in scattering data. |

#### Nonlinear and transport equations

| Skill | Use it to |
|---|---|
| [prove-nonlinear-existence](skills/prove-nonlinear-existence/SKILL.md) | Prove that a nearby exact nonlinear solution exists from a computed approximation. |
| [validate-kinetic-closures](skills/validate-kinetic-closures/SKILL.md) | Test whether retained moments determine a kinetic flux in a stated regime. |
| [verify-conservative-discretizations](skills/verify-conservative-discretizations/SKILL.md) | Verify cell balances, interface fluxes and discrete constraints in a conservation scheme. |
| [validate-equations-of-state](skills/validate-equations-of-state/SKILL.md) | Check thermodynamic tables against one potential and the relevant stability conditions. |
| [verify-radiative-transfer](skills/verify-radiative-transfer/SKILL.md) | Verify transport from emissivity and opacity to emergent radiation. |

#### Spacetime

| Skill | Use it to |
|---|---|
| [verify-spacetime-extensions](skills/verify-spacetime-extensions/SKILL.md) | Check whether a spacetime admits an extension of the specified regularity. |
| [verify-relativistic-evolution](skills/verify-relativistic-evolution/SKILL.md) | Check relativistic initial data, constraint propagation and physical signal extraction. |

### Develop and test mathematical results

| Skill | Use it to |
|---|---|
| [develop-learning-theory](skills/develop-learning-theory/SKILL.md) | Prove what can be learned under a stated sampling model. |
| [validate-probabilistic-inference](skills/validate-probabilistic-inference/SKILL.md) | Check posterior computation, predictive uncertainty and decisions. |
| [apply-information-theory](skills/apply-information-theory/SKILL.md) | Derive information limits and construct codes under the same assumptions. |
| [prove-complexity-bounds](skills/prove-complexity-bounds/SKILL.md) | Prove upper and lower bounds and audit reductions. |
| [prove-uniform-bounds](skills/prove-uniform-bounds/SKILL.md) | Track powers, logarithms and constants to see whether an estimate survives refinement. |
| [analyze-quantum-spectra](skills/analyze-quantum-spectra/SKILL.md) | Separate a Hamiltonian’s low energies from the weight a particular probe places there. |
| [calibrate-lattice-models](skills/calibrate-lattice-models/SKILL.md) | Trace a common calibration through lattice refinements and bound error amplification. |
| [audit-fermion-algebra](skills/audit-fermion-algebra/SKILL.md) | Verify occupation signs, charge sectors and operator identities before projecting. |
| [check-field-reconstruction](skills/check-field-reconstruction/SKILL.md) | Find negative reflected norms and track the assumptions for locality and a common cone. |
| [identify-quantum-subsystems](skills/identify-quantum-subsystems/SKILL.md) | Test whether two observable algebras define independent quantum tensor factors. |
| [control-renormalization-flows](skills/control-renormalization-flows/SKILL.md) | Check invariant domains, fixed point attraction and accumulated error under repeated renormalization. |
| [establish-continuum-limits](skills/establish-continuum-limits/SKILL.md) | Turn all-scale estimates into convergence bounds and test agreement of different refinements. |
| [test-emergent-geometry](skills/test-emergent-geometry/SKILL.md) | Determine which distances are forced by a partial set of pair measurements. |
| [discover-conjectures](skills/discover-conjectures/SKILL.md) | Search for conjectures and challenge them on separate examples. |

**Check two common gaps in a proof.** The first example tracks a ratio whose denominator vanishes. Its upper estimate loses four powers of the spacing. The second has a low excited mode with zero weight in the chosen probe. Run both from the repository root with Python 3.10 or newer.

```sh
python3 -IB skills/prove-uniform-bounds/scripts/bounds.py skills/prove-uniform-bounds/examples/example.json
python3 -IB skills/analyze-quantum-spectra/scripts/spectrum.py skills/analyze-quantum-spectra/examples/example.json
```

Both commands accept `-` for JSON on standard input. Read the conclusion in the returned JSON. A successful calculation can leave the proposed bound open. For a [worked example across scales](skills/engineering-mode/references/spectral-weight.md), compare a sequence of probes with the same spectral gap and different low-energy weight.

**Follow a particle across one dynamical link.** The [six-tool example](skills/engineering-mode/references/lattice-checks.md) checks fermion signs and Gauss constraints, tests a proposed subsystem split, computes spectral weight and follows that weight into a calibration, a reflected norm and a conditional bound. The fixed two-site model isolates each assumption.

```sh
python3 -IB skills/calibrate-lattice-models/scripts/one_link.py
```

**Which distances survive refinement?** In [three quantum states](skills/engineering-mode/references/physics-limits.md), two measured distances agree at every step. A third separates two possible limits. Replay the exact calculation and inspect the Lean proofs of the bounds.

```sh
python3 -IB skills/establish-continuum-limits/scripts/three_states.py
```

Try the [conjecture search](skills/discover-conjectures/references/search.md) from the repository root. Two rules fit six examples. A separate case breaks one, and a Lean proof establishes an equivalence for the other across all natural numbers.

```sh
cd skills/discover-conjectures
python3 -IB scripts/discover.py mine examples/development.json
python3 -IB scripts/discover.py challenge examples/development.json examples/challenge.json
```

### Formalize a physical theory

For a claim about a Hamiltonian, first specify its domain and which states an experiment can prepare. Compare the statement with the resulting theorem and trace the assumptions used by the proof. A valid statement about each finite cutoff can still lack a single bound that works at all cutoffs.

| Skill | When to use it |
| --- | --- |
| [formalize-mathematical-physics](skills/formalize-mathematical-physics/SKILL.md) | Translate a preparation, evolution and readout into a typed model with units and a realizable example. |
| [audit-physical-assumptions](skills/audit-physical-assumptions/SKILL.md) | Separate postulates and fitted inputs from predictions with independent measurements. |
| [verify-operator-theory](skills/verify-operator-theory/SKILL.md) | Check domains, adjoints, forms and the operator used for spectral calculus. |
| [verify-stochastic-analysis](skills/verify-stochastic-analysis/SKILL.md) | Check densities, null sets, conditional laws, stopping and integrability. |
| [verify-theorem-correspondence](skills/verify-theorem-correspondence/SKILL.md) | Compare the checked theorem with the original claim, including quantifier order and limits. |
| [audit-proof-dependencies](skills/audit-proof-dependencies/SKILL.md) | Trace compiled proof dependencies and distinguish logical axioms from local premises. |
| [integrate-formal-theories](skills/integrate-formal-theories/SKILL.md) | Join proofs on one model and test for incompatible assumptions. |

For example, if a proof uses both an unbounded generator and a path law, confirm those facts and check how the two representations are joined.

```sh
python3 -IB skills/engineering-mode/scripts/route.py plan \
  --fact physics-model --fact operator-domain --fact path-law \
  --fact scientific-statement --fact dependency-closure --fact joint-theory
```

The planner selects guides. A theorem still needs a replay in the chosen proof assistant and a separate check of its physical interpretation.

### Verify a scientific result

Give the reviewer the original question and the worker's evidence separately. Each guide below includes a specific executable check. The [verification guide](skills/engineering-mode/references/science.md) explains the supported domains, how to combine checks and what still needs independent review.

| Skill | Decision |
|---|---|
| [formalize-mathematics](skills/formalize-mathematics/SKILL.md) | Check a formal proof or a countermodel against frozen hypotheses and a conclusion. |
| [solve-constraints](skills/solve-constraints/SKILL.md) | Find a feasible assignment or replay an impossibility proof for a precise encoding. |
| [certify-optimization](skills/certify-optimization/SKILL.md) | Certify an optimum, infeasibility or unboundedness under the original constraints. |
| [certify-numerical-computation](skills/certify-numerical-computation/SKILL.md) | Bound a numerical result across a continuous domain, including approximation and rounding errors. |
| [perform-symbolic-computation](skills/perform-symbolic-computation/SKILL.md) | Establish an exact algebraic identity or elimination with explicit domain restrictions. |
| [control-statistical-error](skills/control-statistical-error/SKILL.md) | Control false positives over a family of tests and repeated looks. |
| [verify-exhaustive-search](skills/verify-exhaustive-search/SKILL.md) | Verify coverage, pruning and exact counts in a finite or distributed search. |
| [analyze-dynamical-systems](skills/analyze-dynamical-systems/SKILL.md) | Establish stability, invariance or failure under repeated or continuous dynamics. |
| [verify-differential-equations](skills/verify-differential-equations/SKILL.md) | Verify a proposed ODE or PDE solution against its equation, data and error tolerance. |
| [verify-computational-models](skills/verify-computational-models/SKILL.md) | Establish reachability and quantitative guarantees for a specified computational model. |

**Can an optimum be fractional?** On a triangle, select as many mutually nonadjacent vertices as possible. Replay a feasible selection, a resolution proof, a separate recount and a dual certificate for the continuous relaxation. Run from the repository root with Python 3.10 or newer.

```sh
python3 -IB skills/engineering-mode/scripts/science.py bundle \
  skills/engineering-mode/examples/triangle.json skills/engineering-mode/examples/witnesses.json
```

The integer optimum is one. The relaxation reaches 3/2. Check the [translation from graph to constraints](skills/engineering-mode/references/science.md#one-graph-two-optima) before transferring the result.

### Study feedback and regulation

| Skill | Question |
|---|---|
| [identify-system-dynamics](skills/identify-system-dynamics/SKILL.md) | What dynamics can the measurements distinguish? |
| [verify-regulation](skills/verify-regulation/SKILL.md) | Can any policy succeed with these signals and actions? |
| [design-feedback-control](skills/design-feedback-control/SKILL.md) | Which feedback produces the requested dynamics? |
| [verify-robust-control](skills/verify-robust-control/SKILL.md) | Can a fixed controller keep its promises under uncertainty? |

**Can a stable controller exceed its limits?** Replay [four checks on one system](skills/engineering-mode/references/cybernetics.md) from the repository root. The nominal error halves each tick. With the permitted uncertainty, the worst next magnitude is 15/8 against a limit of 2. Reduce the command bound to 2 in a copy. The signal can demand 17/8 even though the nominal dynamics still decay.

```sh
python3 -IB skills/engineering-mode/scripts/science.py loop \
  skills/engineering-mode/examples/loop.json skills/engineering-mode/examples/replay.json
```

### Study interacting systems

| Skill | Question |
|---|---|
| [model-agent-interactions](skills/model-agent-interactions/SKILL.md) | Could the local rules and schedule produce this history? |
| [analyze-interaction-networks](skills/analyze-interaction-networks/SKILL.md) | Which signals could reach a participant in time? |
| [verify-coarse-graining](skills/verify-coarse-graining/SKILL.md) | Can a smaller model preserve the effects of each action? |
| [analyze-collective-dynamics](skills/analyze-collective-dynamics/SKILL.md) | How likely is the population to reach and maintain agreement? |

[Replay the four-agent study](skills/engineering-mode/references/interactions.md) from the repository root. Two groups with the same vote count reach consensus within two updates with probabilities of 1/8 and 1/4. The checker finds the lost distinction, builds a six-state model and rechecks both predictions on it. The guide shows where the same summary fails on a larger ring.

```sh
python3 -IB skills/engineering-mode/scripts/science.py network \
  skills/engineering-mode/examples/network.json skills/engineering-mode/examples/observations.json
```

### Investigate interconnection and resilience

| Skill | Question |
|---|---|
| [compose-dynamical-systems](skills/compose-dynamical-systems/SKILL.md) | Do connected components define unique signals and account for every stock? |
| [analyze-stochastic-dynamics](skills/analyze-stochastic-dynamics/SKILL.md) | Which states recur and what happens in the long run under a fixed random law? |
| [trace-cascades](skills/trace-cascades/SKILL.md) | Which failures spread beyond the initial shock? |
| [verify-system-viability](skills/verify-system-viability/SKILL.md) | From which states can a controller keep the system safe indefinitely? |

[Replay the delayed review queue](skills/engineering-mode/references/resilience.md) from the repository root. At two new tasks per tick the waiting queue clears at least once with probability 99/100. It eventually overflows with probability one. Admitting one task per tick keeps this queue within its limit for every allowed shock sequence.

```sh
python3 -IB skills/engineering-mode/scripts/science.py resilience \
  skills/engineering-mode/examples/resilience.json skills/engineering-mode/examples/recompute.json
```

### Investigate adaptation and incentives

| Skill | Question |
|---|---|
| [study-adaptive-systems](skills/study-adaptive-systems/SKILL.md) | Can the learning rule itself generate this change of policy or topology? |
| [study-evolutionary-dynamics](skills/study-evolutionary-dynamics/SKILL.md) | Did the population change through replacement or within lineages? |
| [analyze-strategic-interactions](skills/analyze-strategic-interactions/SKILL.md) | Could a participant profit by deviating alone? |
| [study-observer-effects](skills/study-observer-effects/SKILL.md) | Does measuring or publishing a score change future behavior or sampling? |

[Replay a two-person evaluation](skills/engineering-mode/references/adaptation.md) from the repository root. Neither participant can gain by changing alone. Publishing the rubric produces a cycle in which the score rises from 2 to 8 on one step while the independent mean drops from 5 to 1.

```sh
python3 -IB skills/engineering-mode/scripts/science.py adaptation \
  skills/engineering-mode/examples/adaptation.json skills/engineering-mode/examples/outcomes.json
```

### Investigate organization across scales

| Skill | Question |
|---|---|
| [measure-predictive-complexity](skills/measure-predictive-complexity/SKILL.md) | Which histories predict different futures? |
| [test-emergent-mechanisms](skills/test-emergent-mechanisms/SKILL.md) | Which interaction can explain an emergent pattern? |
| [test-critical-phenomena](skills/test-critical-phenomena/SKILL.md) | Does a sharp threshold persist across sizes and sweep protocols? |
| [analyze-nonequilibrium-systems](skills/analyze-nonequilibrium-systems/SKILL.md) | Does a stationary system carry hidden currents? |

[Replay a three-site ring](skills/engineering-mode/references/organization.md) from the repository root. A binary sensor distinguishes two next-step forecasts while hiding a steady clockwise current. Giving the third site its own label reveals the current without changing the dynamics.

```sh
python3 -IB skills/engineering-mode/scripts/science.py organization \
  skills/engineering-mode/examples/organization.json skills/engineering-mode/examples/sweeps.json
```

### Check low-level behavior

| Skill | Use it to |
|---|---|
| [reconcile-data](skills/reconcile-data/SKILL.md) | Reconcile expected source units with actual delivery, including retries, omissions and conflicting records. |
| [verify-incremental-computation](skills/verify-incremental-computation/SKILL.md) | Compare cached or replayed results with clean computation at each promised cutoff. |
| [verify-memory-safety](skills/verify-memory-safety/SKILL.md) | Trace ownership, bounds and reclamation across unsafe calls, borrowed buffers and cancellation. |
| [verify-atomics](skills/verify-atomics/SKILL.md) | Check atomic publication and visibility against the language memory model. |
| [verify-failure-atomicity](skills/verify-failure-atomicity/SKILL.md) | Check durable outcomes when writes or recovery stop partway through. |
| [enforce-authority](skills/enforce-authority/SKILL.md) | Limit who can act on which resource and when that permission must still hold. |
| [protect-data-flow](skills/protect-data-flow/SKILL.md) | Check what private values can change across public and authorized channels. |
| [design-algorithms](skills/design-algorithms/SKILL.md) | Choose an algorithm and establish what it may discard, how much work it does and why. |
| [verify-numerics](skills/verify-numerics/SKILL.md) | Check machine arithmetic, approximation error and threshold decisions. |
| [optimize-kernels](skills/optimize-kernels/SKILL.md) | Optimize hot paths, layout, vector tails and device transfers with a correct fallback. |

### Draw, render and interact with a model

| Skill | Use it to |
|---|---|
| [draft-engineering-drawings](skills/draft-engineering-drawings/SKILL.md) | Reconcile dimension sources, draft coordinated views and check the exported sheet against known measurements. |
| [render-3d-scenes](skills/render-3d-scenes/SKILL.md) | Build a readable 3D scene and check scale, orientation, lighting, visibility and selection in the rendered view. |
| [design-responsive-interactions](skills/design-responsive-interactions/SKILL.md) | Keep live feedback accurate and controls reachable through gestures, delayed results and viewport changes. |

### Choose and delegate work

| Skill | Use it to |
|---|---|
| [qualify-agent-workflows](skills/qualify-agent-workflows/SKILL.md) | Compare changes to instructions or routing on matched tasks and determine how much supervision a workflow needs. |
| [allocate-work](skills/allocate-work/SKILL.md) | Choose feasible outcomes across initiatives under constraints on review, compute, deadlines and builder attention. |
| [partition-failures](skills/partition-failures/SKILL.md) | Split a shared failure into independently reproducible assignments while preserving component interactions. |
| [isolate-workspaces](skills/isolate-workspaces/SKILL.md) | Provide independent services, state and side-effect destinations for workers, including reset and expiry. |

### Build and integrate

| Skill | Use it to |
|---|---|
| [plan-delivery](skills/plan-delivery/SKILL.md) | Break work into independently checkable units and expose dependencies. |
| [coordinate-workers](skills/coordinate-workers/SKILL.md) | Allocate ownership, verify integrated changes, and measure how many workers the queue can sustain. |
| [design-retries](skills/design-retries/SKILL.md) | Handle duplicate requests and lost acknowledgments across external effects. |
| [design-concurrency](skills/design-concurrency/SKILL.md) | Protect a genuinely shared invariant under conflicting operations. |
| [assess-impact](skills/assess-impact/SKILL.md) | Trace compatibility across clients, stored data, deployment, and rollback. |
| [migrate-interface](skills/migrate-interface/SKILL.md) | Move consumers safely and establish when the legacy path can be retired. |
| [automate-change](skills/automate-change/SKILL.md) | Turn a mechanical sweep into a previewable, repeatable, resumable operation. |
| [enforce-lint-rules](skills/enforce-lint-rules/SKILL.md) | Run applicable checks while editing and turn repeated source guidance into a precise lint diagnostic with a repair and recheck command. |
| [comment-code](skills/comment-code/SKILL.md) | Deprecated name kept for old workflows. Follow `enforce-lint-rules` for current source guidance. |

### Carry a guarantee from design into production

| Skill | Use it to |
|---|---|
| [map-guarantees](skills/map-guarantees/SKILL.md) | Find every route that can affect a promised behavior and record its evidence or open obligations. |
| [compose-guarantees](skills/compose-guarantees/SKILL.md) | Check that local contracts jointly establish a shared promise, including resource budgets and progress during upgrades. |
| [design-verified-core](skills/design-verified-core/SKILL.md) | Isolate a critical decision so its implementation can be verified and its assumptions identified. |
| [certify-results](skills/certify-results/SKILL.md) | Design a small checker for a witness supplied by a solver, optimizer, or other result producer. |
| [verify-protocol](skills/verify-protocol/SKILL.md) | Check what can go wrong across retries, crashes, and conflicting operations, and what progress requires. |
| [check-refinement](skills/check-refinement/SKILL.md) | Determine whether a replacement preserves the contract that other components rely on. |
| [gate-integration](skills/gate-integration/SKILL.md) | Require interpretable results for all expected checks on the actual combined candidate. |
| [qualify-release](skills/qualify-release/SKILL.md) | Establish which claims apply to the packaged artifact and the configuration about to run. |
| [monitor-assumptions](skills/monitor-assumptions/SKILL.md) | Detect changes to a proof's operating assumptions and identify which decisions are affected. |

### Operate a production service

| Skill | Use it to |
|---|---|
| [map-service-capacity](skills/map-service-capacity/SKILL.md) | Establish the supported traffic and resource envelope for each workload mix, including a burst or a lost worker. |
| [evaluate-canary](skills/evaluate-canary/SKILL.md) | Decide whether exposure should advance, hold, or recover using an identified candidate, a control and user objectives. |
| [rehearse-recovery](skills/rehearse-recovery/SKILL.md) | Measure service restoration and data loss in an isolated drill, including acknowledged records and side effects. |

### Build with System One models

Start with one input and follow the model output to its consumer. Keep authority, exact calculations and writes in application code. A complete TypeSafe Jev decision service uses all seven guides. A System One encoder feeding search needs evidence, workflow and signal checks, even when it never answers a question. The [Jev documentation review](docs/jev-documentation-review.md) links to the underlying design guidance.

Every path through this family requires [verify-contracts](skills/verify-contracts/SKILL.md). The [contract examples](skills/build-with-system-one/references/contracts.md) show how to reject stale, missing or mismatched readings, bind evidence to the implementation and enroll checks in a project. [Formal examples](skills/build-with-system-one/references/proofs.md) separate proven invariants, bounded schedules and tests from measured model quality.

| Skill | Use it to |
|---|---|
| [build-with-system-one](skills/build-with-system-one/SKILL.md) | Identify the actual capabilities, consumer, applicable guides and checks for every use. |
| [prepare-system-one-evidence](skills/prepare-system-one-evidence/SKILL.md) | Trace input provenance, permissions, cutoffs and candidate coverage. |
| [design-system-one-questions](skills/design-system-one-questions/SKILL.md) | Select Noul, Choice, Score, or experimental Box and give each question the evidence it needs. |
| [integrate-jev-api](skills/integrate-jev-api/SKILL.md) | Implement the native, Python, or JavaScript adapter and distinguish valid readings from failures. |
| [compose-system-one-workflows](skills/compose-system-one-workflows/SKILL.md) | Batch independent judgments, stage dependent ones, and turn uncertain readings into explicit policy outcomes. |
| [validate-system-one-signals](skills/validate-system-one-signals/SKILL.md) | Check the meaning and quality of probabilities, locations, rankings, features or streams. |
| [evaluate-system-one-decisions](skills/evaluate-system-one-decisions/SKILL.md) | Compare outcomes on held-out cases, measure wrong actions and review burden, and decide whether a change merits promotion. |

### Build assessments, benchmarks, and simulations

Use these when a product grades a response, samples cases for an assessment or benchmark, or simulates an external procedure. For a benchmark, first establish that each case can be scored fairly. Then check which cases the release actually exercised.

| Skill | Use it to |
|---|---|
| [validate-assessment-items](skills/validate-assessment-items/SKILL.md) | Independently solve a learner- or model-facing item, challenge its key or rubric, and bind the review to the revision that will be graded. |
| [summit-training-data-test-questions](skills/summit-training-data-test-questions/SKILL.md) | Design AfterQuery Summit biology and medicine questions that combine niche specialist knowledge with demanding inference. Create complete items, refine draft prose and support brainstorming, notation and format checks. |
| [audit-assessment-blueprints](skills/audit-assessment-blueprints/SKILL.md) | Compare intended coverage with the eligible bank and the assessment forms or benchmark cases actually delivered. |
| [test-simulation-fidelity](skills/test-simulation-fidelity/SKILL.md) | Replay reference scenarios and find where the simulator's observable behavior diverges from the procedure it represents. |

### Verify and review

| Skill | Use it to |
|---|---|
| [verify-journey](skills/verify-journey/SKILL.md) | Run a real product journey and read back its observable effects. |
| [test-stateful-features](skills/test-stateful-features/SKILL.md) | Generate and replay sequences against a running product and check independent, user-visible properties. |
| [test-contract](skills/test-contract/SKILL.md) | Check that a behavioral test catches a defect and survives a valid refactor. |
| [verify-contracts](skills/verify-contracts/SKILL.md) | Design or prove a caller-visible guarantee and state what remains assumed. |
| [maintain-proofs](skills/maintain-proofs/SKILL.md) | Determine whether an earlier proof still applies after code or environment changes. |
| [challenge-change](skills/challenge-change/SKILL.md) | Independently reproduce findings and identify consequential unresolved questions. |
| [measure-performance](skills/measure-performance/SKILL.md) | Measure correctly completed work, tail behavior, and meaningful product impact. |
| [review-readability](skills/review-readability/SKILL.md) | Discover where a new maintainer loses track of ownership or mutation. |

### Maintain the product and the team

| Skill | Use it to |
|---|---|
| [diagnose-defect](skills/diagnose-defect/SKILL.md) | Distinguish competing causes and locate the first violated invariant. |
| [prevent-recurrence](skills/prevent-recurrence/SKILL.md) | Find recurring causes in a bounded review and test safeguards against genuine mistakes and allowed cases. |
| [recover-disk-space](skills/recover-disk-space/SKILL.md) | Respond to a low-space warning, identify recent growth in builds and downloads, and automatically reclaim finished artifacts released by their owners. |
| [record-decisions](skills/record-decisions/SKILL.md) | Preserve consequential choices, supporting evidence, and corrections across workers. |
| [verify-developer-docs](skills/verify-developer-docs/SKILL.md) | Run first-use and recovery guides against the documented release. |
| [founder-brief](skills/founder-brief/SKILL.md) | Turn updates from selected workstreams into a concise set of founder decisions. |

## Acknowledgments

NyeStack draws inspiration from Lauren Tan’s pstack. Her work on verifiable engineering, independent review, and agent coordination informed this collection. The [original design reference](https://github.com/cursor/plugins/tree/6c011afe77bfca5e31f6b007b85547565a9a4105/pstack) and [pstack 0.15.51](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack) informed the workflow examples, including bounded tuning and comparisons of instruction changes.
