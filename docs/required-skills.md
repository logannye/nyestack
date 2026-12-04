# Required skills in an engineering workflow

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

## At worker dispatch

Supply the worker’s full assignment with `--task` and each planned repository-relative write with `--path`. Managed `brief` and `dispatch` recognize direct requests to use catalogued skills. They also recognize three kinds of English task descriptions: an outbound operation with an uncertain result, a changed integration revision with earlier checks, and an observed disk-space failure or warning. These rules use nearby facts and can miss a paraphrase or a risk disclosed only inside a file. Read the specialist index and repeat `--require` for additional skills that the work calls for, including ambiguous cases. Use the project's trusted policy and trusted installed guides. The published launcher reads each required guide completely before starting the process and supplies its text and the task on standard input. Route workers only to commands that consume that input as their task. `brief` prints the same packet without starting a worker. For an ordinary task with no matched skill use `--ordinary`. It cannot waive a matching rule.

```sh
gate="$HOME/.agents/skills/engineering-mode/scripts/skill_gate.py"
python3 "$gate" --policy .nyestack/skill-policy.json brief \
  --task task.txt --path skills/my-skill/scripts/check.py --require design-retries
# From a trusted worktree, use a configured worker within its existing authorization.
python3 "$gate" --policy .nyestack/skill-policy.json dispatch \
  --task task.txt --require design-retries -- codex exec -
```

For a worker created through an API, carry the generated brief into its input. On discovery of a new condition, deliver the additional guide before that portion proceeds. For example, an operation that may have succeeded before its acknowledgment was lost needs `design-retries`. Use a deterministic check when it satisfies the guide and report the evidence. No launcher can infer every undisclosed path, guarantee that a model understood the input, or grant authority to act outside the task.

## Handoff for a NyeStack PR

The protected target's policy selects skills from the actual Git delta, including changes the worker did not predict. The final PR head needs a Git trailer for each required skill when a rule matched. Self-reported evidence is attributable to its author. The verifier independently reads candidate objects and executes its **own** checks. For this repository its checks include the candidate README catalog, full specialist index and explanations on touched shipped Python modules and named functions as applicable. Readability, truthful reasoning and unnamed callbacks still need review. Instructions on other shipped source formats are backed by a handoff requirement where configured.

Use a trusted checkout of the target branch as the authority. If it differs from your working checkout, the commands below still inspect the working repository for its staged change. Update the trusted checkout to the actual target revision before use.

```sh
# TRUSTED is a checkout of the current target branch, without the proposed edits.
gate="$TRUSTED/skills/engineering-mode/scripts/skill_gate.py"
policy="$TRUSTED/.nyestack/skill-policy.json"
python3 "$gate" --policy "$policy" requirements --base origin/main --candidate INDEX
```

The requirements output lists each matched path and protected check. A separately assigned skill appears with `assigned_by_operator` even when no path rule covers it.

For each listed skill, supply a short, specific command, result or artifact from the actual work. Repeat `--require` when recording additional semantic obligations. For example, if the only matches are `comment-code` and `qualify-release`, create the message after staging the changes:

```sh
notes=$(python3 "$gate" --policy "$policy" trailers --base origin/main --candidate INDEX \
  --evidence "comment-code=$COMMENT_EVIDENCE" --evidence "qualify-release=$PACKAGE_EVIDENCE") &&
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

Use this mode within a controlled fleet where the operator owns dispatch and acceptance. NyeStack's public contribution policy also admits ordinary interactive development and consequently requires the revision-bound handoff and protected artifact checks. Its public GitHub workflow does not pretend to possess controller records for other users’ clients. A delivery receipt proves which bytes were supplied for that specific output tree. Behavioral checks are still necessary.
