# Acceptance boundary model

**Question.** Can a delayed verifier completion, an old combined revision, a missing overlap check, or a duplicate message cause a second or invalid authoritative acceptance? A worker can propose results. Only the controller can commit acceptance.

Run from the design bundle root with Python 3.10+ and the standard library.

```sh
python3 -B model/check.py
python3 -B model/storage_replay.py
```

The saved JSON files record the design-time runs. The state exploration is deterministic. SQLite versions vary by Python build. The storage replay compares observable outcomes independent of the version string and requires file-backed WAL support. Neither command needs cloud access or writes to a repository.

## Explicit-state contract

There is one target acceptance slot, two possible grant epochs, and three target snapshots. First A's base can move while the baseline verification requirement stays the same. Then integration with B introduces a separate overlap check. Each grant has a fixed subject and can be delivered repeatedly. A superseded worker can keep its results and its earlier favorable precheck. The model also permits a valid acceptance preceding the supersession to stay in the historical record.

The authoritative effect is adding one durable acceptance for the specific target. At that instant the result must come from the current, live grant, refer to the current combined candidate, and cover every required check for that candidate. A repeat has no additional effect. Dispatch and evidence-generation records are distinct from this effect. In the actual design a worker's publication of an ordinary immutable cache entry can have different reuse rules from this final acceptance.

| Transition | Production operation represented | Atomicity assumption |
|---|---|---|
| Advance target | Target/base changes or an overlapping branch joins the integration candidate | The authorized publisher reads a trusted, versioned target. |
| Issue, deliver, redeliver, expire | Grant a monotonic work identity, retain or replay its message, or revoke it in the store | Grant allocation and revocation are serialized for this slot. A worker's clock or belief cannot extend the grant. |
| Record a pass | Authorized verifier supplies an observation for the attempt's subject | The model trusts the observation's origin and subject. A transport delay may leave an old observation arriving late. |
| Precheck then publish | Check readiness, then conditionally write one durable acceptance | Readiness may be stale by publication time. The final conditional operation checks the current target, grant and evidence together and enforces uniqueness. |

The BFS checks every enabled transition out of every reachable state in the reference, including stuttering deliveries and rejected repeat proposals. It counts 631 reachable states, 2,579 enabled transitions and 964 duplicate-dispatch self-loops. Successful acceptance is reachable for each target and after takeover with the old worker still holding a prepared proposal. No fairness or eventual-progress property was proved. An indefinitely delayed message or an exhausted grant budget can prevent completion.

The independent observer rejects a wrong publication at the moment of effect. The four isolated mutations each produce the expected counterexample. `results.json` records the shortest trace found for a split fence check, stale subject reuse, missing overlap verification and duplicate effect. The model constructs the changed target's obligations directly. It does not test whether an analyzer can discover a real interaction between A and B.

## SQLite correspondence fixture

`storage_replay.py` uses real autocommit connections to a fresh SQLite WAL file. The publisher performs one conditional insert over the current target, epoch, live flag, trusted receipt and required mask. The acceptance table's unique target key makes the repeat idempotent. A separate observer reads back the final row. The grant and subject mutations each remove exactly one predicate and each permits one forbidden write; the fixture resets its own table between these controls. Two independent publisher connections synchronize at a barrier before offering identical valid completions. Exactly one commits.

The recorded SQLite 3.53.4 run observed zero insertions for an expired grant, superseded grant, stale subject and missing overlap check. The valid duplicate attempts produced counts 0 and 1 and one durable acceptance for the combined target. This is a correspondence check for these local store schedules. In particular:

- The model's expiry transition stands for a trusted transactional revocation or equivalent authoritative deadline check. Neither fixture implements a wall-clock lease service.
- The fixture's connection setup represents controller authority. A deployed adapter must actually isolate credentials, authenticate receipts and bind them to exact policy, tool, data, artifact and candidate identities.
- The SQLite target row and evidence masks stand in for versioned production inputs. The fixture does not establish atomicity between SQLite and a remote ref update, merge action, status publisher or deployment. Qualify that publisher using real optimistic preconditions or a serialized authority before enabling it.
- No unbounded concurrency, linearizability of another store, crash durability, network partition handling, receipt signing, security boundary, production performance or traffic capacity was tested. Replay these schedules against the chosen production adapter before making its decision binding.

## Unchanged-code plan supersession

A separate SQLite regression fixes the head and combined tree throughout. A trusted assignment advances the plan epoch from E1 to E2 and changes its digest by adding an adapter obligation. The fixture exercises two schedules on separate connections. Publication and actionable lookup each require the full active plan identity.

1. A passing E1 result was recorded before E2. The historical E1 decision survives. It immediately disappears from the actionable view once E2 becomes current.
2. The E1 verifier result arrives for publication only after E2 becomes current. It cannot publish, even though the code matches. A partially satisfied E2 receipt also cannot publish. A complete E2 receipt succeeds.
3. Run both schedules again on fresh stores with a head-only publisher and read path. This negative control exposes the formerly green epoch or welcomes the delayed E1 result under the stronger plan. Even eventually observing a valid E2 result does not repair the earlier false authorization.

Run `python3 -B model/plan_epoch.py` from the bundle root. See `plan-epoch-results.json`. These four separate schedules are additional SQLite checks. They do not change the explicit-state exploration counts above. The fixture does not implement a provider's branch protection or prove that a delayed network status can be revoked there.
