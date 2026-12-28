# Required skills in an engineering workflow

For work in the formal discovery program, include the [discovery charter](discovery-charter.md) and [current milestone](../ROADMAP.md#first-milestone-across-all-three-components) in the project instructions and any authorized handoff. Keep project-specific text outside the managed block. Check the effective instructions and installed readers in each client. Use the [research handoff](../ROADMAP.md#one-research-handoff) and [acceptance cases](../ROADMAP.md#tests-every-component-must-agree-on) for transfers and changes to the underlying rules. Give a worker the exact question, permitted scope and intended use. Ask for the relevant domains, shared structure and proof state, including a failed transfer or missing premise. Keep the evidence and the decision to rely on it with the receiving project.

The short startup rule applies to the coordinator and each worker. Open the applicable guide and use it before the work it governs, even when the change is easy. Reassess when the task changes. If a required guide is unavailable, leave its obligation open. Working software, verified on the requested revision, is the goal. An instruction or a commit message alone cannot authorize a merge.

## Turn on the common instructions

After installing NyeStack, preview the exact instruction changes from a project directory. The following commands use the default global skills location. For a project-only installation use its local `.agents/skills` directory.

```sh
adopt="$HOME/.agents/skills/engineering-mode/scripts/adopt.py"
python3 "$adopt" preview --root .
python3 "$adopt" apply --root .
python3 "$adopt" check --root .
```

For your own defaults use `--personal` instead of `--root .`. Preview, apply, check and remove have the same meaning at either scope. The script preserves existing project instructions and supports the configured Codex and Claude homes. A local project `CLAUDE.md` imports the common `AGENTS.md`. Commit the project files to extend the rule to new checkouts. Check the effective instructions in fresh sessions and explicitly include the assignment when a child starts without project context. Other clients need an instruction source they actually load, or a controlled launcher. Ordinary skill installation alone does not adopt this rule.

After a skills update, repeat the preview, apply and check at each adopted scope you manage. In a fresh session, check the effective rule and run an [unhinted routing exercise](../tests/routing/README.md). Check for overlapping personal and project instructions. The adopter updates its own intact block and preserves surrounding text. To restore the earlier rule, preview and apply the previous trusted release's template with its adopter.

### Codex alone

Add `--codex-only` to preview, apply, check or remove to manage only the Codex instruction files, including an active override. This option skips the Claude instruction targets. A shared project AGENTS.md can still be referenced from another client. Use [single-agent routing](../skills/engineering-mode/references/decision-routing.md#one-codex-agent) for direct work. A local review cannot bypass protected checks or required delivery.

## At worker dispatch

For mixed assignments use the [decision planner](../skills/engineering-mode/references/decision-routing.md) before dispatch. Run `route.py plan` with the trusted task, policy, write paths and confirmed facts. Pass file observations separately through `--signal`. Resolve open questions and pass the plan’s `gate_args` array directly as arguments with the same inputs. Recommendations are for inspection. Retain earlier requirements and recheck the policy against the actual changes at acceptance.

Supply the worker’s full assignment with `--task` and each planned repository-relative write with `--path`. Managed `brief` and `dispatch` recognize direct requests to use catalogued skills. They also recognize English descriptions of System One development, an outbound operation with an uncertain result, a changed integration revision with earlier checks and an observed disk-space failure or warning. For System One, [confirm applicable facts](../skills/build-with-system-one/SKILL.md) in the planner and pass its full `gate_args` to the worker. A family assignment always brings the entry and contract guides. Enroll project paths and checks in protected policy for durable coverage. These rules use nearby facts and can miss a paraphrase or a risk disclosed only inside a file. Read the specialist index and repeat `--require` for additional skills that the work calls for, including ambiguous cases. Use the project's trusted policy and trusted installed guides. The published launcher reads each required guide completely before starting the process and supplies its text and the task on standard input. Route workers only to commands that consume that input as their task. `brief` prints the same packet without starting a worker. For an ordinary task with no matched skill use `--ordinary`. It cannot waive a matching rule.

```sh
gate="$HOME/.agents/skills/engineering-mode/scripts/skill_gate.py"
python3 "$gate" --policy .nyestack/skill-policy.json brief \
  --task task.txt --path skills/my-skill/scripts/check.py --require design-retries
# From a trusted worktree, use a configured worker within its existing authorization.
python3 "$gate" --policy .nyestack/skill-policy.json dispatch \
  --task task.txt --require design-retries -- codex exec -
```

Use one UTF-8 task file per assignment. The launcher recognizes a direct request on its own line, including a bullet or numbered item such as `- Use design-retries`. It also accepts the Codex and Claude Code forms. Put each decision on its own line or repeat `--require` for obligations the text may leave ambiguous. Repeat `--path` for additional writes. A repeated singleton such as `--task`, `--assignment` or `--candidate` stops the command before an earlier value can be lost. Use separate invocations for different assignments.

For a worker created through an API, carry the generated brief into its input. On discovery of a new condition, deliver the additional guide before that portion proceeds. For example, an operation that may have succeeded before its acknowledgment was lost needs `design-retries`. Use a deterministic check when it satisfies the guide and report the evidence. No launcher can infer every undisclosed path, guarantee that a model understood the input, or grant authority to act outside the task.

### Resume a managed assignment

For parallel or interrupted work, the [session controller](../skills/engineering-mode/references/route-sessions.md) saves each plan and review outside the worker checkout. Route each slice before dispatch. Keep the protected policy, current subject and independent results under controller ownership. Use the session’s dispatch arguments with a fresh delivery record and the handoff arguments with the existing acceptance gate. Recompute the protected checks against the combined candidate even when every assigned worker passed.

### Carry the assignment through acceptance

With the updated trusted launcher, `requirements`, `trailers` and `check` accept the same optional `--task` file as dispatch. Keep the assignment under controller ownership. Use the same task and explicit `--require` options at every step. Each matched skill's `task_reason` in `requirements` explains the task evidence alongside path checks and operator assignments. These obligations add together. The launcher does not mine the candidate's files for instructions.

For projects with enrolled guarantees, the integration owner can [include the current verification plan](../skills/engineering-mode/references/verification-gate.md#carry-the-plan-into-the-handoff) on `requirements`, `trailers` and `check` for committed revisions. Pass the controller's `--context`, `--stage`, full `--head`, `--base` and `--candidate` IDs and any `--require-guarantee` assignments. Recompute the plan after amending the commit. The handoff reports the current plan digest and covers the required guides. The independent verifier decides whether the evidence actually satisfies the checks.

For example, if reading a report reveals that the worker will recommend a build based on saved timings, supply that specialist explicitly. From the candidate checkout with a trusted installation and policy, inspect the staged work with

```sh
python3 "$gate" --policy "$policy" requirements --base origin/main --candidate INDEX \
  --task "$assignment_file" --require measure-performance
```

Use the [handoff commands](#handoff-for-a-nyestack-pr) below with those two extra options. To verify the assignment itself, also pass the [controller's delivery record](#require-a-controller-issued-delivery-record) and assignment ID to `check`. With `--task`, the result reports `task_delivery_verified`. It is true only after checking that record against the supplied task text, read as UTF-8 with normalized line endings. Without a record it is false. Omitting `--task` preserves the existing path and guide checks without comparing task text.

If the task changes, dispatch the revised task with the full set of requirements, a new assignment ID and a fresh receipt before relying on delivery. A receipt for different task text fails this comparison even when the output tree and guide list match. Independently check the worker's result on the combined candidate.

## Run actionable source checks while editing

Use [enforce-lint-rules](../skills/enforce-lint-rules/SKILL.md) for first-party shipped source. Give workers the fast command for their repository and include it in corrective diagnostics. In a trusted NyeStack checkout, try the packaged checker on a working file:

```sh
python3 -B skills/engineering-mode/scripts/lint_source.py -- examples/fleet/check.py
```

For an untrusted checkout use the corresponding script from a trusted base or installation, with the working directory set to the candidate. The same Python checks run inside the protected skill-evidence verifier on matching changed files at integration. `NYE001` catches a bare exception handler that can swallow an interruption. `NYE002` catches mutable literal defaults shared across calls. Each finding identifies the location, consequence, a supported fix and how to recheck it. A syntax error is reported as `NYE000` and cannot yield a clean result. These rules do not assess every behavior or the quality of human explanations.

For example, this is the diagnostic for a bare handler on line 3 in a trusted checkout. A worker can use it before pushing a commit:

```text
examples/worker.py:3:1: NYE001 Bare except catches cancellation and interpreter exit along with normal errors.
  Fix: Catch the specific recoverable exception. Use finally for unconditional cleanup.
  Recheck: python3 -B skills/engineering-mode/scripts/lint_source.py -- examples/worker.py
```

Use the consuming repository's native compiler, linter, dependency checks and tests for its own source and policies. When one recurring comment describes something the checker can observe, turn it into a tested rule and put the reason and repair in its diagnostic. Retire the redundant reminder once the check works. Preserve license notices, directives and public API documentation. Move long rationale to decision records or developer docs, retaining a short reference at the code when it matters to correct use.

**Migrating older installs.** `comment-code` is retained for explicit invocations and points to `enforce-lint-rules`. Replace the old name in worker templates and source policy entries. Use `python-lint` for the new protected Python check. Re-run the preview, apply and drift check at the intended project or personal scope after installing the update. The adopter preserves text outside NyeStack's managed block; inspect any separately maintained instructions that still prescribe a comment on every function. A PR introducing the migration is evaluated by the existing target branch's rules until it merges.

## Handoff for a NyeStack PR

Check the [capability declarations and generated coverage](capabilities.md) for changes to tools, resources, controls or supported claims. Protected changes require a separate successor decision. A successful inventory establishes classification only. Verify the [actual targets and controls](target-replay.md) before relying on them.

The protected target's policy selects skills from the actual Git delta, including changes the worker did not predict. The final PR head needs a Git trailer for each required skill when a rule matched. Self-reported evidence is attributable to its author. The verifier independently reads candidate objects and executes its **own** checks. For this repository its checks include the candidate README catalog, full specialist index and a bounded Python AST lint pass over changed files matched by the shipped source policy. The protected check reads the candidate as Git objects. It does not import or run candidate code. Other configured source formats require a handoff. Use their language-native linter or architecture check and describe remaining gaps.

Use a trusted checkout of the target branch as the authority. If it differs from your working checkout, the commands below still inspect the working repository for its staged change. Update the trusted checkout to the actual target revision before use.

```sh
# TRUSTED is a checkout of the current target branch, without the proposed edits.
gate="$TRUSTED/skills/engineering-mode/scripts/skill_gate.py"
policy="$TRUSTED/.nyestack/skill-policy.json"
python3 "$gate" --policy "$policy" requirements --base origin/main --candidate INDEX
```

The requirements output lists each matched path and protected check. A separately assigned skill appears with `assigned_by_operator` even when no path rule covers it.

For each listed skill, supply a short, specific command, result or artifact from the actual work. Repeat `--require` when recording additional semantic obligations. For example, if the only matches are `enforce-lint-rules` and `qualify-release`, create the message after staging the changes:

```sh
notes=$(python3 "$gate" --policy "$policy" trailers --base origin/main --candidate INDEX \
  --evidence "enforce-lint-rules=$LINT_EVIDENCE" --evidence "qualify-release=$PACKAGE_EVIDENCE") &&
git commit -m "Explain the shipped change" -m "$notes"
python3 "$gate" --policy "$policy" check --base origin/main --candidate HEAD --head HEAD
```

Set those environment variables from the checks you actually performed. If the change introduces another rule, include its evidence too. A handoff binds the declared skill guide bytes and changed Git objects. Editing those inputs invalidates it. A later commit can carry corrected trailers without rewriting other contributors' history. When the head is behind the base, check the actual merge candidate. An unrelated base change can preserve the author’s evidence for the same delta; the combined candidate still needs its own hosted checks.

## Enforce it in a repository

The checked-in [policy](../.nyestack/skill-policy.json) belongs to NyeStack. A consuming repository should define its own path conditions, ship its own outcome tests, and keep merging under its own controls. Rules use case-sensitive repository-relative globs (`*` may span directories). All matching rules apply; there is no skip flag at acceptance. The generic `handoff` rule requires the skill record. Pair it with a protected repository-specific CI check for the promised behavior. Use operator-supplied `--require` flags for trusted job metadata or decisions that paths cannot express. Protect the upstream policy, job definitions and credentials appropriate to the project.

The [hosted verifier](../.github/workflows/skill-evidence.yml) uses the current base's workflow, policy, guide files and verification script. Candidate files are treated as Git objects. The job checks the actual integration parents and publishes `NyeStack / skill evidence` for the PR. A separate unprivileged package job runs the tests. Configure main to require a PR and three up-to-date checks from GitHub Actions: `NyeStack / skill evidence`, `package`, and `NyeStack / formal examples`. The last check inspects the combined revision on every PR. Changes to the proof and model examples, their guides or their test machinery run Lean and TLC, including their negative controls. An unrelated revision can pass this check without downloading either tool. The [GitHub ruleset definition](../.github/nyestack-main-ruleset.json) records the expected settings for this repository. Adding a workflow file alone does not configure a protected branch. Keep administrator rights and status-writing credentials restricted. These checks cannot constrain someone authorized to change their enforcement settings. For a first adoption, verify the new workflow on a disposable PR after its trusted base has landed. Existing release, review, and permission requirements still apply.

A passing handoff establishes precisely what the protected checks verified. It does not prove that an arbitrary interactive agent read a file, establish that a prose claim is true, or infer every applicable semantic trigger. Keep judgment-dependent work with a qualified verifier and make critical outcomes independently checkable at the actual merge or release boundary.

### Allow the verifier’s event on GitHub

Since [December 2, 2026](https://blog.github.com/changelog/2026-12-02-github-actions-will-block-pull-request-target-by-default-in-affected-public-repo/), GitHub blocks `pull_request_target` by default in affected public repositories. Branch protection cannot start a blocked workflow. Once the reviewed verifier is on the default branch, a repository administrator can use the [Actions policy API](https://docs.github.com/en/rest/actions/policies) to allow that event for **only** `.github/workflows/skill-evidence.yml`. First confirm that the privileged job executes only base-owned code. Keep tests that execute the candidate in the separate unprivileged workflow.

From a trusted checkout, inspect the effective policies, including inherited policies. Replace `repo` when adopting this in another repository.

```sh
repo=logannye/nyestack
endpoint="repos/$repo/actions/policies"
version='X-GitHub-Api-Version: 2026-03-10'
policy_file=.github/nyestack-skill-workflow-policy.json
gh api -H "$version" --paginate "$endpoint?has_parents=true&per_page=100" \
  --jq '.policies[] | {id, name, source, enforcement}'
```

Inspect the scope and rules of applicable policies. If the exact policy is already active, use its ID for verification. If the allowance is absent and existing policies permit it, an administrator can create the [path-scoped policy](../.github/nyestack-skill-workflow-policy.json) with the following command. Preserve unrelated policies and avoid repository-wide event exceptions.

```sh
id=$(gh api -H "$version" -X POST "$endpoint" --input "$policy_file" --jq '.id')
```

Read back the ID from the API and compare it with the tracked request. This command applies to a repository-owned policy.

```sh
gh api -H "$version" "$endpoint/$id" | jq -e --slurpfile expected "$policy_file" \
  '{name, enforcement, conditions, rules} == $expected[0]'
```

On a disposable PR, trigger a fresh qualifying event. Confirm that missing required evidence produces a failing `NyeStack / skill evidence` status on that head. Commit a valid handoff and confirm that the status passes on the new head. If no run appears, check the repository’s Actions policy insights before changing the verifier or branch requirements.

### Require a controller-issued delivery record

For jobs that must prove guide delivery, set `"require_delivery": true` in the **trusted** policy. The managed dispatcher then requires `--assignment ID --delivery-log FILE --result-repo CHECKOUT` before the worker command. It passes the guides to the worker, waits for successful exit and binds the receipt to the clean, committed output tree. The controller must allocate the ID, keep the receipt directory outside the worker's writable and credential scope, and retrieve the receipt independently for acceptance. Use the same ID and trusted file with `check --assignment ID --delivery-log FILE`. Every strict-mode assignment needs a receipt, including work with no matching file path. Include evidence for every guide in the receipt, repeating `--require` with `trailers` for semantic obligations. The gate rejects a missing receipt or an omitted guide. Never accept a receipt uploaded by the implementation worker. A shared user account with unrestricted filesystem access does not establish this isolation.

A receipt-bearing dispatch launches the command at the Git root of `--result-repo`, even when the controller starts elsewhere or names a subdirectory. Relative worker paths resolve there. Use absolute paths for any runner outside that checkout. Without a receipt, dispatch keeps its original working directory. Check the receiving checkout independently. A working directory cannot confine a worker that changes directories, supplies its own repository arguments or uses other credentials. Enforce isolation in the execution environment and give one writer exclusive access until the controller records the tree.

Use this mode within a controlled fleet where the operator owns dispatch and acceptance. NyeStack's public contribution policy also admits ordinary interactive development and consequently requires the revision-bound handoff and protected artifact checks. Its public GitHub workflow does not pretend to possess controller records for other users’ clients. A delivery receipt proves which bytes were supplied for that specific output tree. Behavioral checks are still necessary.

## Enroll a verifiable promise

The installed [planner and receipt specification](../skills/engineering-mode/references/verification-gate.md) defines the policy, inputs, return codes, and trust assumptions. Pick a narrow observable property, assign the checks by stage, and commit the manifest to the trusted target before using it to judge subsequent changes. A first enrollment PR cannot prove itself with a policy absent from its base.

For a worked adapter, see [NyeStack's policy](../.nyestack/guarantees.json) and [base-owned observation](../skills/engineering-mode/scripts/verify_repository_lint.py). The GitHub workflow fixes the target to this repository's main branch and the assignment to generation 1 for that immutable candidate and policy. It creates its own receipt after a complete successful scan, then asks the gate to verify it. It accepts an out-of-scope decision only when a fresh trusted plan returns zero obligations. There is no mutable assignment service in this integration. Consumer fleets that strengthen assignments on unchanged code must independently supply the current generation and prevent stale publication at the destination.

Use [the runnable verification exercises](../examples/verification/README.md) to test the controls. Keep candidate runners unprivileged and test that the destination actually rejects a failing observation. In a repository without a protected status the result remains advisory. Record actual human review time, useful accepted changes, queue delays, rework, and cost before increasing the fleet.
