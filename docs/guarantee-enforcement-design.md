# Proposed design for verifying work from parallel agents

**Status: design proposal.** NyeStack already routes skill guides and checks a protected policy on its own pull requests. The distributed workflow below is a proposed extension. It is not a deployed service, a merge authorization, or a claim about production throughput.

The [installed verification gate](../skills/engineering-mode/references/verification-gate.md) now implements path selection, explicit assignments and checking independently supplied receipts against the current plan. The repository applies it to a [protected Python lint observation](../.nyestack/guarantees.json). The [full design and runnable studies](../examples/verification/README.md) separate these shipped capabilities from the proposed distributed service, graph discovery and live rollout controls.

## Give a critical property an owner and a check

One useful property is that an old worker can never publish after another worker takes ownership. The repository should identify the protected publication operation, its direct callers, every supported entry that can reach it, the actual atomic grant check, and the owner who can change that contract. Include background and repair commands. Give static analysis a known view of supported source languages and storage credentials. An unrecognized writer reopens the property.

Adopting repositories would declare a versioned guarantee ID, supported inventory, owner, required guides, executable checks per stage, trusted issuers, evidence invalidation rules, and an operational response. The deterministic planner would combine known risks, explicit coordinator assignments and the previous and current dependency graphs. A coordinator should be able to require an entire guarantee when new facts emerge, even with no source diff. Merely delivering a skill guide does not establish its outcome.

Put mechanically recognizable constraints into diagnostics. Include a stable rule ID, file and span, what broke, its consequence, a concrete repair, and a local recheck. Where scheduling defeats linting, run a bounded model and replay its counterexample through the real adapter. Where an assumption can drift in production, specify the observed predicate, cohort, window, missing-signal behavior and response owner. Preserve legal notices, tool directives, and documentation that forms part of a public contract.

## Decide on the combined work

Two isolated changes can pass individually while one adds a caller to a helper and the other grants the helper access to protected state. Recompute reachability on the combined tree, including unchanged intermediaries. Compare against the old tree so deletion, renaming and a change to the oracle cannot erase a duty silently. A harmless neighboring change should stay cheap. An uncertain critical change holds until a stronger independent check or policy-owner decision settles it.

Identify an acceptance decision with the repository, target ref, exact parents and combined tree, stage, configuration and current policy. Include the controller's assignment generation and digest of the entire verification plan. If a new obligation is added on the same code, the earlier green remains historical. It loses authority for the current decision. At release, also bind the bytes actually delivered. Cohort observations belong to the deployment and time window that produced them.

## Parallelize checks safely

Workers may run independent jobs concurrently. Coalesce identical in-flight work within a trust domain and reuse a completed result only when all semantic inputs, including the checker and its assumptions, still agree. Always bind a fresh final decision to the current target and plan. Use a single conditional write in the authoritative store to compare the current grant, subject and required evidence, then record at most one accepted effect. Delayed results cannot clear the successor's check. An external merge or release also needs an enforceable precondition at the destination. A head-only GitHub status cannot provide this for every target or plan. Where the destination cannot enforce it, keep that action under its existing independent controls.

Budget verification separately from generation. Track offered, admitted, late, held, invalidated, wrong and timely decisions by tenant and resource class, alongside actual cost and human review time. Bound queue depth, fan-out and retries. Preserve capacity for small independent changes. A budget exhaustion is an explainable hold. No safety decision becomes green to satisfy a latency target.

## First adoption

Start in shadow mode with one existing release boundary, such as proving that a tested wheel came from the exact combined revision and that a fresh consumer installed those same bytes. Establish valid and deliberately wrong controls for revision, target, issuer and artifact digest. Test an added obligation on an unchanged head. Confirm that a protected destination blocks the wrong result and admits a valid alternative under actual hosting controls before promotion. Keep early checks and public releases under their existing authorization. Measure accepted changes per actual builder-hour, first-pass quality, rework, false holds and escaped failures. Expand only after those measures justify the added machinery.
