---
name: integrate-jev-api
description: Implement or check TypeSafe Jev System One calls over HTTP, Python, JavaScript or framework wrappers. Use for serialization, model upgrades, images, response validation, failures and replay.
---

# Integrate the Jev API

Apply `build-with-system-one` first. Use this guide for a Jev boundary, including a generated request, workflow node or middleware. For another provider use its own interface and capabilities.

Give application code one narrow boundary for evaluating state. Its successful result contains observations bound to their question IDs, model, and evidence. Its failure result explains what was unavailable. Keep externally visible actions in the caller's policy. An unanswered question must never silently become a negative finding.

## Identify the actual transport

Inspect the lockfile, server endpoint, and caller. Use the [native REST contract](https://api.typesafe.ai/openapi.json), the installed SDK's interfaces, or the specific gateway contract. An example from one transport does not establish how another spells its fields. Select a model ID and feature set supported on that transport. For a threshold or policy evaluated on a pinned version, check the returned model identity before reusing its evidence. The account's models list can omit supported pinned IDs. See [Models](https://docs.typesafe.ai/models).

Record the contract revision, question IDs, state preparation, model, and SDK version in a test fixture. For a stateless retry, preserve the same evidence and questions. For a subsequent decision that consumes a previous answer, build a new explicit state. Questions in one call cannot read their siblings' answers. Bind each concurrent response to its own request, evidence identity and tenant.

Capture a synthetic request after all overrides and the corresponding value after parsing. Compare both with the intended contract. A wrapper may omit descriptions, threshold probabilities, derive a confidence field or discard details. See [wrapper checks](references/adapter-contract.md#framework-wrappers). Use `prepare-system-one-evidence` when preprocessing changes inputs and `validate-system-one-signals` when interpretation changes.

## Implement the boundary

1. **Construct one request.** Use stable, unique question IDs, the appropriate primitive, and criteria valid for that primitive. Include only authorized evidence. Preflight model context, serialized bytes and media. Prefer batching independent questions about the same state. Bound concurrent requests, inputs, retries and queueing to fit both the service deadline and organization limits. See the [adapter reference](references/adapter-contract.md) for SDK differences and bounds.
2. **Validate before returning observations.** Match the exact expected question IDs and their tags, including after SDK parsing. Reject duplicate or missing IDs, unknown answer kinds used by policy, and discrepancies with the declared choice set or score rubric. Check probabilities, confidences and coordinates are finite and within range. Validate approximate normalization at a documented numerical tolerance. Preserve an explicit null Box confidence. Ignore unrelated additive metadata if compatible. Treat missing required decision data as a failure. A well-shaped answer can still be factually wrong.
3. **Keep failures and retries explicit.** Distinguish schema or capability failures, credentials or billing problems, transient overload, caller cancellation, deadline expiry and an ambiguous lost response. Use one retry owner with bounded attempts and time. Keep effect deduplication separate from retrying inference. If evidence is incomplete, use the caller's documented failure or review path.
4. **Make replay meaningful.** Record request ID when available, requested and returned model identity, question and preparation versions, usage when known, latency and failure category. For caching, identify the provider, pinned model, exact content or digest including assets, complete questions, serialization or preparation version, feature flags and visibility boundary. Invalidate assumptions when aliases move or access changes. Store policy version separately so recorded observations can be replayed against a changed policy. Follow the project's retention rules for raw evidence, replies and logs.
5. **Exercise the public adapter.** Start with synthetic native or SDK fixtures and a mock transport. Include a valid answer, a missing answer, wrong primitive, shifted score legend, null Box confidence, reordered concurrent replies, an exhausted transient failure, and an invalid request that runs once. Where retries can precede an effect, exercise a lost reply and verify the effect happens at most once. Confirm SDK parsing cannot hide an omitted answer. Live inference and model quality are separate checks with their own authorization and labeled data.

Use `verify-contracts` to enforce the binding from request to observation. In the actual adapter test a zero Noul and an omitted Noul. Remove the completeness check on a scratch copy and confirm the test catches the omission. If concurrent deliveries can affect state, pair `verify-protocol` with a reordered replay. Recheck changed SDK assumptions with `maintain-proofs`.

Deliver the adapter contract, checked revision and transport, runnable tests and observed results. Identify what still needs an authorized live integration or model-quality evaluation. Use the [official SDK guides](https://docs.typesafe.ai/sdk) when the installed SDK or deploy target differs.
