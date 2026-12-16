# Plan and check repository guarantees

Use the installed [verification command](../scripts/verification_gate.py) to give agents the same scoped obligations as the integrator. It reads a manifest from the trusted base commit, matches changed paths between that base and the combined candidate, adds guarantees assigned by the coordinator and emits a versioned plan. A separate invocation recomputes the plan and checks the supplied observations. Raw receipts require a trusted channel. For signed observations see [independent attestations](../../compose-guarantees/references/systems.md). For worker assignments use [signed review](route-sessions.md#require-signed-review-at-a-local-destination) to bind the actual result to a private use decision. The gate does not contact GitHub or grant permission to deploy.

## Try a combined change

With [compose-guarantees](../../compose-guarantees/SKILL.md) installed alongside this skill, run the [startup exercise](../scripts/try_composition.py) from any directory with Git and Python 3.10+.

```sh
python3 -I -B "$HOME/.agents/skills/engineering-mode/scripts/try_composition.py"
```

Three independent edits make A wait for C, B wait for A and C wait for B. The exercise builds eight combined candidates in a temporary Git repository and reads the waits from each candidate's committed files. For the seven configurations that can start, check the returned ranks against the expected startup rounds. For all three edits together, expect a hold with the dependency cycle. The CLI also holds a receipt without its evidence and a previous candidate's receipt.

These ranks order prerequisites. They give no startup deadline. The exercise assumes readiness persists and enabled services eventually respond. It runs both roles locally. In a real project, an independent observer must capture every required wait, including any added by deployment settings. Follow the [contract registry guide](../../compose-guarantees/references/contracts.md) to enroll that check.

## Enroll a guarantee

Have the repository owner establish `.nyestack/guarantees.json` as a regular tracked file in the trusted base. Existing repositories without a manifest can adopt this command independently of the skill-delivery gate. A candidate cannot activate or replace its own base policy.

```json
{
  "version": 1,
  "guarantees": [{
    "id": "saved-settings",
    "paths": ["src/settings/*", "src/storage/*", "schema/settings.sql"],
    "skills": ["verify-journey", "verify-contracts"],
    "stages": {
      "merge": [
        {"id": "readback", "issuer": "public-driver"},
        {"id": "normalization", "issuer": "lean-runner"}
      ],
      "rollout": [{"id": "cohort-readback", "issuer": "release-observer"}]
    }
  }]
}
```

Supported stages are `merge`, `deploy`, `release` and `rollout`. Every declared stage must have at least one check. Each guarantee and each check within a guarantee and stage needs a unique ID. Skills are dispatch instructions. Their names cannot establish a passing result. Pin the checker, oracle, configuration and allowed guide IDs in the controller's protected registry. Protect policy and registry changes separately so a candidate cannot weaken the next run.

Patterns use case-sensitive Python `fnmatchcase` on slash-separated repository-relative paths. A `*` can match slashes. A rename contributes its old and new paths. Deleted files still count. This version supports explicitly enrolled paths and coordinator assignments. An indirect dependency, external writer or unsupported language can escape a path-only manifest. Include the relevant shared modules and configuration or have independent discovery supply `--require-guarantee ID`. An unknown ID or one without obligations at this stage is an input error. Recompute assignments from a trusted source at the decision boundary.

## Plan on the combined revision

Use a trusted local Git clone containing the promised commits, Python 3.10 or later and Git. For a synthetic two-parent integration commit, pass its first parent as the base and its second as the head. A single commit directly on the base can be checked as a fast-forward by naming the same head and candidate. Squash, rebase and octopus histories need an explicitly created two-parent integration candidate or separate qualification. A caller who chooses the wrong target or ignores a new generation can still accept obsolete work.

Provide the current context from the controller. Here is a merge example. The sample digest must be replaced by the SHA-256 of the actual pinned configuration, including the toolchain, checker, feature map, oracle and any environment or model boundaries that affect the result.

```json
{
  "target": "example/settings:main",
  "generation": 7,
  "config_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

A deploy, release or rollout context also requires `artifact_sha256` for the artifact being judged. Include cohort, configuration and observation policy in the pinned execution context when they matter. The controller owns the monotonic generation. Advance it when assignments, authorities or other relevant inputs change, even if the code is unchanged.

```sh
gate="$HOME/.agents/skills/engineering-mode/scripts/verification_gate.py"
python3 "$gate" plan --repo "$CHECKOUT" --base "$BASE" --head "$HEAD" \
  --candidate "$CANDIDATE" --stage merge --context "$CURRENT_CONTEXT" \
  --require-guarantee saved-settings
```

Supply full Git object IDs. The JSON output identifies the base, head, candidate, tree, stage, target, generation, configuration, selected paths, guide names, check/issuer pairs and the digest of the plan. It also binds the manifest bytes and the verifier file bytes. Changing the head on an identical tree, changing policy, updating the tool or adding another obligation invalidates old receipts. Use the same trusted tool installation for planning and judgment.

## Carry the plan into the handoff

Give the integration owner one brief covering the joint decision. Combine the planner’s skill list with the task, changed paths and operator assignments. Before implementation, give each worker only the obligations for its slice. Use repeated `--require` on `brief` or `dispatch` for known decisions, including ones revealed by a plan. Each receipt covers one worker and its resulting tree.

For a committed candidate the installed [skill gate](../scripts/skill_gate.py) can recompute the plan directly. Use the same protected inputs as the planner. For the example above, set `POLICY` to the trusted skill policy and `TASK` to the integration assignment.

```sh
handoff="$HOME/.agents/skills/engineering-mode/scripts/skill_gate.py"
python3 "$handoff" --policy "$POLICY" requirements --repo "$CHECKOUT" \
  --base "$BASE" --head "$HEAD" --candidate "$CANDIDATE" --task "$TASK" \
  --context "$CURRENT_CONTEXT" --stage merge --require-guarantee saved-settings
```

Repeat the same options on `trailers` and `check`. Pass only actual additional assignments through `--require-guarantee`. Compare the reported `plan_sha256` with the independently recomputed plan on the current revision. A changed head, including a message amendment, needs a fresh plan and observations for that subject. A guide handoff covers the delta and guide bytes. Even when that handoff passes, missing verification evidence still holds the decision. Keep the independent `verify` step.

Omitting the planning options retains ordinary skill checks. A staged `INDEX` has no committed identity, so use explicit guide assignments there. Projects requiring this connection must supply the planning options in their trusted controller.

## Obtain evidence and check it

Keep the candidate unprivileged. Have independently controlled observers test this subject, interpret the actual assertions and return one protected receipt per obligation. For example, a driver should reopen the application in a fresh session and read the saved value. A proof runner should check the named theorem, its permitted assumptions and its correspondence to the shipping code. For a bounded protocol model, verify the selected invariants, model parameters and the real adapter's critical schedule. A status string alone cannot establish any of these claims.

A receipt has exactly these fields. The sample digests represent the calculated plan digest and the separately retained evidence bytes.

```json
{
  "version": 1,
  "plan_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "guarantee": "saved-settings",
  "check": "readback",
  "issuer": "public-driver",
  "status": "pass",
  "evidence_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
}
```

The trusted caller must identify the issuer from its authenticated transport or isolated runner, verify the evidence bytes and their relation to this plan, and keep these files outside candidate control. This command checks data consistency only. A fabricated receipt containing the right strings can pass if the caller accepts its provenance. It neither validates signatures nor downloads evidence by digest.

```sh
python3 "$gate" verify --repo "$CHECKOUT" --base "$BASE" --head "$HEAD" \
  --candidate "$CANDIDATE" --stage merge --context "$CURRENT_CONTEXT" \
  --require-guarantee saved-settings \
  --receipt "$PUBLIC_DRIVER_RECEIPT" --receipt "$LEAN_RUNNER_RECEIPT"
```

| Result | Meaning |
|---|---|
| Exit 0, `pass` | Each applicable obligation has exactly one matching passing receipt for this plan. |
| Exit 1, `hold` | Evidence is missing, duplicated, unexpected, failed, unknown, stale or from the wrong named issuer. The JSON lists affected obligations and corrective action. |
| Exit 2 | The command could not establish a plan or parse the inputs. Correct the reported field, object, bound or schema before rerunning. |
| Exit 3, `not-applicable` | No enrolled obligation applies at this stage. Keep the repository's ordinary checks. This result alone cannot authorize a merge or release. |

Use a trusted workflow and immutable action subject to enforce results. Reading a green response and later publishing a stale decision remains possible without an atomic target check at the actual action. Use a fresh host-enforced candidate or another authority that can compare the current target and plan when it acts. Keep any integration advisory until the host admits a valid candidate and blocks a stale or malformed one.

Try the [installed settings example](verification-quickstart.md) to see an independent observation earn a pass.

## Scope and replay

JSON inputs are limited to one MiB each. File names from Git and reported matching paths each have an eight MiB limit. There are limits of four million glob comparisons and 4,096 obligations per decision. A bound violation reports an error. The tool neither drops matches nor claims partial verification. These bounds do not establish distributed throughput, liveness, or correctness of a consuming service.

From the NyeStack repository, run `python3 -B -m unittest discover -s tests -p test_verification_gate.py`. The suite exercises a real combined commit and a linked worktree, deletion, a changed manifest, additive assignments, unchanged-code stale results, incorrect artifact and issuer, missing and duplicate results, and legitimate acceptance.

## Compose several guarantees

For a shared guarantee, use the [contract registry](../../compose-guarantees/references/contracts.md) with a protected joint observer. A trusted base containing `.nyestack/contracts.json` requires the matching installed `compose-guarantees` skill. The planner expands the affected contracts and adds their premises. For each required receipt pass an additional `--evidence FILE` containing the exact typed observation. Check origins and reports independently. Projects without this registry retain the original receipt protocol.

For independently signed observations, discovered build inputs, deterministic reuse, artifact links and executable specialist checks, follow [systems enrollment](../../compose-guarantees/references/systems.md). An enrolled `observers` map requires authenticated bundles even if the caller supplies otherwise valid unsigned receipts.
