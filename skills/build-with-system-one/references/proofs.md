# Check a System One policy at the point of use

A ticket can enter at most one of two queues. Even a convincing choice must wait for a risk result and evidence that this particular queue fits. The [recipient](../scripts/policy.py) exposes the assignment log independently of the return value. The [triage fixture](../examples/triage.json) uses synthetic signals. Its example cutoffs have no empirical authority.

## Locate the promise

For `ticket-assignment`, the trusted caller binds a principal, tenant, ticket and operation to one opaque scope. All writers share one live `Ticket` instance for that scope. A positive revision identifies the evidence, candidate catalog, model, adapter and policy together. Call `correct()` when any changes and `revoke()` to withdraw the grant. A correction cannot undo an existing assignment. Remediation needs a separate authorized operation.

Bind each reading to its scope and revision at collection. Verify the provider envelope, IDs, units and winner before constructing a `Reading`. Queue A is 0 and B is 1. The example takes exact integer basis points, so 0.1 is 1000 and 0.9 is 9000. Withhold an unrepresentable or missing value. If rounding is needed, establish its error and prove that it cannot turn a refusal into an assignment. The example assumes a trusted caller and ordinary immutable data. It cannot detect a forged grant or a stale reading relabeled as current.

| Claim | Check | Limit |
|---|---|---|
| The [Lean guard](../formal/Policy.lean) accepts exactly when authorized, vacant, current, paired with the winning queue, risk in 0–1000 and fit in 9000–10000. | `SystemOne.eligible_exact` covers every natural-number input, optional score and Boolean flag. A legal boundary witness fails under a strict risk cutoff. | Scope matching and wire validation happen outside this theorem. |
| The [delivery protocol](../formal/Delivery.tla) assigns at most once and each recorded effect was authorized, current and eligible at commit. | [TLC configuration](../formal/Delivery.cfg) checks `Safe` for one ticket, two revisions, two queues, one revocation, arbitrary delays and repeated deliveries. | The model abstracts the score checks into one Boolean. No crash recovery, fairness or progress claim. |
| The Python implementation follows these decisions in the exercised cases. | Compare 6,048 guard evaluations against Lean. Replay events through the recipient from a witness history for each reachable abstract state. Read its log and compare the 16 projected states with TLC. | Finite conformance checks leave a general refinement proof open. |
| Admitted readings produce the expected effects under contention. | Replay all seven triage cases at `Ticket.commit`, then test concurrent writers, a lost reply, malformed readings, conflicts and revocation. Remove duplicate protection and require the replay to catch it. | These tests cover the in-memory recipient. Model quality needs separate measurement. |

## Follow one contested delivery

1. A worker reads revision 1 with permission. A correction advances the ticket to 2 under the recipient lock. The worker's delayed commit returns `stale`. Without `current = r`, TLC finds a receipt for revision 1 at revision 2.
2. A worker submits an admissible revision 2 reading. The grant check, revision comparison, occupancy check and append share one lock. The append is the effect. Assume the reply is lost.
3. An identical retry returns `duplicate`. A different payload for the occupied operation returns `conflict` while authorization and revision remain current. The log contains one entry. Removing the vacancy guard allows two writes.

Each correction or revocation maps to its named model action. An accepted append maps to `Deliver`. A withheld reading, refusal or lost reply leaves the modeled state unchanged. The receipt retains the grant and revision at commit, so later changes do not invalidate historical effects. Test a real persistent recipient separately. Include recovery writers, deduplication lifetime, unknown outcomes and a crash between commit and acknowledgment in its model. Check authorization and uniqueness atomically at the authoritative store.

## Replay from a NyeStack checkout

Use Python 3.10+, Git, an absolute `LEAN` path for Lean 4.37.1, Java 21 on PATH and `TLA_JAR` pointing to the v1.7.4 release pinned by `.github/workflows/formal-examples.yml`.

```sh
python3 -IB tests/check_system_one_proofs.py --lean "$LEAN" --tla-jar "$TLA_JAR"
python3 -IB -m unittest discover -s tests -p test_system_one_proofs.py
python3 -IB -m unittest discover -s tests -p test_system_one_enrollment.py
```

Retain the tool versions, candidate, configuration, full command output and counterexamples. Require only `propext` and `Quot.sound` for the theorem, 36 positive guard cases, 35 generated states, 16 distinct states and an empty search queue. TLC must find a concrete violation when each of vacancy, grant, revision and eligibility is removed individually. An unrelated tool failure leaves that control unresolved.

## Enroll the consuming project

Adapt the [guarantee](../examples/enrollment/guarantees.json) and [contract](../examples/enrollment/contracts.json) into the consuming repository's trusted base under `.nyestack/`. Merge entries with existing policy. Cover all writers, dependencies, models, configuration, tests and formal artifacts. The example uses `src/tickets/policy.py` and `formal/`. Changes under `src/` outside that assignment need classification. Inventory external writers separately.

The proof rule's `statement_sha256` covers **every byte** of `formal/Policy.lean` including the definition, statement, proof, boundary witness, axiom query and final newline. Recompute it from the reviewed Git blob. A change requires reviewing premises and rechecking the model, adapter and consumer before authorizing the successor policy.

Run the trusted `engineering-mode` verification gate's `plan` for the combined candidate. Follow the `compose-guarantees` registry procedure to collect four independently controlled observations. The proof observer validates the theorem, definitions, toolchain and transitive axioms. The other observers retain separate bounded, conformance and consumer reports. Bind each report digest and exact evidence bytes to that plan, authenticate the issuers, and rerun `verify` at the decision boundary. The enrollment test uses fixture reports to exercise the real CLI. Unsigned records alone cannot establish origin or that a check ran.

For a feature extractor, replace the queue rule with the actual consumer invariant, such as compatibility of encoder revision, vector space and index before search. Replace the theorem, implementation mapping, witnesses, failure controls and enrollment together. Reopen changed assumptions with `maintain-proofs`. Keep an unverified target on hold.
