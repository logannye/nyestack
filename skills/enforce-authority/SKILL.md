---
name: enforce-authority
description: Decide whether a user, service or agent may perform a specific effect. Use for delegation, tenant isolation, privileged writes, revocation and delayed jobs. Use protect-data-flow for what recipients can learn.
---

# Bind permission to the effect

Start at the destination. Name the principal, tenant, object, action and instant at which permission must hold. Obtain that rule from the policy owner. Distinguish authority to enqueue, authority to execute and authority to release the result. If policy intentionally grants a durable right at submission, specify its limits before judging a later revocation.

1. Follow the authenticated principal across every in-scope entry point, including worker retries, repair paths and agent tools. Resolve the object's tenant at the authoritative store. Identify who may delegate each permission, to whom, for how long and whether a recipient can delegate again. Deny an unrecognized combination. Avoid letting a worker's broader service account silently replace the caller's rights.
2. Place enforcement where the effect can still be prevented. For a grant required at commit, identify how the decision and commit share a serialization point. Rechecking earlier in a worker leaves a window for revocation. Use `verify-protocol` for competing transitions. Use `enforce-architecture` to restrict alternate paths. Keep the ability to change a policy or approve a release outside the authority granted to implement the feature.
3. In an isolated synthetic fixture, capture actual decisions and committed effects separately. Match every receipt to the independent recipient ledger after processing settles. Test an allowed request, a change in each scope dimension, revocation while queued and expiry at the boundary. A denied response with a completed export violates the contract. So does a blanket refusal of authorized work.

## Replay a queued export

Install this skill, `engineering-mode` and `compose-guarantees` side by side from the same release. Run the [seven-case example](scripts/check.py) with Python 3.10+.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" enforce-authority
```

The trusted policy gives a single `grant` and an `others` object, each with `principal`, `tenant`, `resource` and `action`. Use distinct synthetic IDs for each corresponding pair. IDs match `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`. Nonnegative 63-bit ticks satisfy `queued_at < effect_at < expires_at`. The grant is active at submission. Revocation takes effect before the decision at its tick. Each case starts fresh.

Facts contain `cases` with exactly `granted`, `revoked`, `expired` and `other_<field>` for each field. Change only the named field for each alternate request. Each row carries the `request` scope, `queued_at`, `effect_at` (the attempted commit tick), `revoked_at` (null except for revocation), `decision` (`allow` or `deny`) and the observed `effects` list. In the expiry case attempt the commit exactly at expiry. In the revocation case revoke at the attempted commit tick. Only the grant control may produce an effect, exactly once, with the requested `scope` and tick `at`.

Report the policy version, writer paths, observed matrix and untested delegation or timing cases. The predicate checks supplied rows. A trusted observer must establish event order and ledger completeness on the combined implementation. A synthetic pass grants no operating privileges.
