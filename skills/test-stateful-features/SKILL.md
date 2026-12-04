---
name: test-stateful-features
description: Generate and replay sequences of user actions against a running product to check properties across feature interactions. Use when action order, retries, or persisted state can break a promise that individual journeys miss.
---

# Test interacting features on a running product

Pick a promise that spans actions and an observation that would settle it. For a single prescribed path, `verify-journey` already covers execution and readback. Use stateful property testing when several valid histories lead to a result the caller relies on.

1. **Map the actions.** Reuse the project's driver or build a small one for this feature. Map each user action to its UI control, public API call or CLI command, required state, observable result and state it can affect. Give the generator stable action names and symbolic handles for created objects so it can revisit them. Keep product selectors and wire details in the driver. Include a way to read the result through the interface whose behavior is promised.
2. **Define an independent expectation.** Derive allowed outcomes from the contract or a small reference model over the generated inputs. Keep the model independent of the product's decision code. Specify which properties hold after every action and which require completion, reload or a second session. For asynchronous work, use a documented completion condition and deadline. A missed contractual deadline is a violation when the observer can establish it. Lost telemetry alone leaves the result unknown. Distinct durable effect identities can witness duplication even with other events missing.
3. **Generate and observe histories.** Start each case on an isolated fixture in an authorized test environment. Give concurrent workers separate stores, accounts or namespaces and route external effects to test recipients. Use a bounded action count and run budget. Generate valid progress, repeated actions and meaningful rejected actions, including nearby cases the product must allow. Record which transitions and properties were actually exercised. A generator that almost always fails setup or never reaches the risky interaction gives little evidence.
4. **Shrink and replay failures.** Preserve the initial state, concrete action sequence, observed results, build, configuration, driver version and seed. Capture relevant scheduling choices when controllable. Remove actions or simplify inputs while preserving prerequisites and the same violated property. Replay from a fresh fixture and record whether the result reproduces. Keep the minimized case as a regression when implementing tests. Report completed, discarded and inconclusive cases alongside failures and unexercised interactions.

For an import CLI that promises idempotency by request key, generate submissions, retries and list operations across process restarts. Two submissions with one key must leave one completed import. The same payload under two new keys must be allowed to create two imports. Read back the completed import identities. Two identical log lines could describe a single effect.

This supplies evidence for the histories exercised against the named build. Continuous production monitoring needs its own instrumentation, coverage and operating budget.
