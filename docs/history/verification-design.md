# Requiring evidence for consequential software changes

> Historical design note for the pinned baseline. See the installed gate and public runtime and formal exercises for the implementation now available. Use the [current README](../../README.md) for operating instructions.

**Decision brief, December 4, 2026.** Audited [NyeStack main at ecdcd95](https://github.com/logannye/nyestack/tree/ecdcd956e0d6af5bc4e2a3a575d525c7fa22e58c). The design below is a proposal for adopting repositories. No repository configuration was changed.

## What the current gate establishes

The [active ruleset](https://github.com/logannye/nyestack/rules/28790092) requires skill evidence, package CI and the formal-examples check on an up-to-date PR. The [trusted verifier](https://github.com/logannye/nyestack/blob/ecdcd956e0d6af5bc4e2a3a575d525c7fa22e58c/.github/workflows/skill-evidence.yml) evaluates the combined Git tree using the base branch's policy and script. The package and formal workflows execute checks on the candidate. An author can propose changes to those test definitions. The ruleset currently requires zero approving reviews and does not require code-owner approval. For a critical guarantee, put independent evaluation or owner approval around changes to the checker, its oracle, and its scope.

The [path policy](https://github.com/logannye/nyestack/blob/ecdcd956e0d6af5bc4e2a3a575d525c7fa22e58c/.nyestack/skill-policy.json) serves the skill distribution. It prescribes selected path-to-skill handoffs and structural checks on the package catalog, routing index, and explanations on changed shipped Python modules and named functions. NyeStack's [formal workflow](https://github.com/logannye/nyestack/blob/ecdcd956e0d6af5bc4e2a3a575d525c7fa22e58c/.github/workflows/formal-examples.yml) decides whether the two formal skill directories, verification runner, or workflow changed. Relevant changes run the pinned Lean and TLC checks. On an unrelated PR the check can succeed without running either tool. The [hosted formal run](https://github.com/logannye/nyestack/actions/runs/47440692352) on the audited revision checked both examples and their intentionally incorrect variants.

### Reproduce the dispatch observation

In a checkout of the audited revision, run the following read-only command. The proposed path is an input to the dispatcher. No lease file is created.

```sh
gate=skills/engineering-mode/scripts/skill_gate.py
task='Change lease takeover so two workers can finish out of order. Once a replacement owns the job, the old worker must never publish a result.'
printf '%s\n' "$task" | python3 -B "$gate" --policy .nyestack/skill-policy.json \
  brief --task /dev/stdin --path examples/fleet/lease.py | grep '^Required guide '
```

Observed one guide, `comment-code`. Adding `--require verify-protocol --require monitor-assumptions` delivered three. This measures the managed launcher on this input. A native agent can identify and apply more guides. A consuming repository can also configure additional rules.

## Proposed policy for a worker lease

Write one auditable property first. **After worker B takes ownership, worker A cannot publish a result under its old grant.** Decide exactly when ownership changes and when a result becomes visible. A result committed by A *before* reassignment remains valid.

| Enforcement point | Check and evidence |
|---|---|
| Source architecture | Own publication in one storage operation that checks the grant and writes the result atomically. Inventory service calls, background jobs, repair commands and migrations with write access. A changed dependency, new writer, isolation setting or grant schema reopens the property. |
| Static and fast tests | Resolve calls or dependencies into the protected write surface and reject an unauthorized writer. Establish a valid neighbor. Exercise both a current grant and a stale grant through the narrow interface. Record which supported languages and access paths discovery covers. |
| Protocol and implementation | Changes to grant handoff, ordering or atomicity invoke `verify-protocol`. Check explicit model bounds and produce a counterexample without the fence. Replay the counterexample through the real storage adapter and observe who actually published. Infrastructure or adapter changes can invalidate the correspondence while the model remains unchanged. |
| Production | Enforce the stale-write rejection at commit. Observe the committed grant through an independently meaningful signal. Count successful stale publications separately from correctly rejected attempts. Define owner, coverage, observation window and handling for missing data. A safety breach holds rollout expansion and invokes the authorized recovery procedure. |
| Trust | The controller assigns required guides. The candidate's combined-tree check recomputes affected properties. An independent verifier checks required outcomes and binds evidence to the tested tree, tool/configuration and release artifact. Changing the rule or disabling its observer requires separate policy-owner review. |

### Acceptance tests for the policy

1. A copy edit that mentions leases incurs no formal job. The repository's normal checks still run.
2. A current worker successfully publishes. A worker superseded before publication cannot. Separately verify that the implementation still admits a write completed before reassignment.
3. Disable the atomic grant check in a disposable fixture. The adapter test must fail. Remove the analogous model condition and TLC must exhibit the forbidden history.
4. Introduce a repair command that reaches the protected state through a new helper. Discovery must flag the new writer even if individual unit tests are green. Document unobservable paths such as access through separately administered credentials.
5. Present a passing result for an old base, altered configuration or different artifact. Acceptance must withhold the claim. Remove production telemetry and rollout expansion must stay on hold under the configured policy.
6. Compose two individually passing branches that together expose a new write route. Verify the actual combined tree triggers the obligation. Repair the failing change and rerun the affected checks.

## Smallest first adoption

Pilot one existing property in Rosalind before generalizing the policy format. A candidate packaging release should identify the exact target branch, base, head, combined checkout and output artifact digest. Start in observation mode on consecutive already-requested changes. Freeze expected decisions, valid alternatives and failure controls in advance. Make the check mandatory after establishing that it catches stale inputs, accepts a valid matching candidate, and handles incomplete evidence predictably.

Run cheap checks for each worker. Run deeper checks on changes affecting the guarantee and revalidate the combined candidate. Reuse evidence only when the relevant code and dependency closure, verifier, model, configuration and claimed artifact still match. Track accepted work per actual builder-hour, first-pass quality, rework and escaped defects, false holds, CI queue time and cost per accepted change. The earlier Rosalind pilot measured handoffs over six captured PRs. It did not measure live production defects or human hours.
