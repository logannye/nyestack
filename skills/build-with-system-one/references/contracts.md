# Check a System One consumer

Start with the caller's promise. For example, a nominated team must fit the ticket, and even a very likely nomination cannot bypass the risk check. An encoder may produce a perfectly finite vector whose coordinate space is incompatible with the index. In each case record the software behavior required for **every** permitted model value. Keep an empirical estimate of model quality separate.

## Freeze and replay a case set

1. Define one consumption boundary. Give the build, model, adapter, input construction and policy immutable identifiers. Include transforms, versions of prompts and rubrics, thresholds, units, configuration and dependency locks in those identities. Define which outputs must be present together and who can authorize each effect. Use separate contracts for different sets of required outputs.
2. Before changing the implementation, freeze a trusted case manifest from an independent reference. Choose positive cases, close negatives, ties, unavailable responses and stale revisions. Make each necessary condition fail alone. Include combinations that can mask one another. Verify that the input fixtures really exercise the intended conditions. For time-dependent or concurrent paths also model ordering and replay schedules.
3. Inject controlled responses through the actual adapter and call the public consumer. An independent driver must capture the evidence identity, normalized values actually admitted, use or hold decision and ordered effect IDs observed at the recipient. Verify missing and duplicate effects by inspecting the recipient after retries. Preserve raw reply and failure classifications separately under project data rules. Never generate a passing capture by copying the expected output.
4. Run the installed checker. Remove a required answer, change a subject revision, swap two valid outputs or duplicate a protected effect in a disposable capture. Require rejection at the relevant case or field. Restore the original and recheck. A differently ordered case list with intact IDs should pass.

```sh
skill="$HOME/.agents/skills/build-with-system-one"
python3 -IB "$skill/scripts/check_contract.py" contract.json observed.json
```

The [triage contract](../examples/triage.json) and [capture](../examples/triage-observations.json) illustrate an authorized assignment with six independent ways to prevent a write. The [encoder contract](../examples/encoder.json) and [capture](../examples/encoder-observations.json) illustrate admitting a query into a compatible index without a write or question. These are synthetic format examples. Use project fixtures and independent observations for acceptance.

## Version 1 format

Use UTF-8 JSON with no duplicate keys. The contract contains `version` equal to 1, `subject`, `outputs`, `guards` and `cases`. The capture names the SHA-256 of the exact contract bytes as `contract_sha256`, the same `subject` and its observed `cases`. Pin both digests externally. Subject fields `build`, `model`, `adapter`, `inputs` and `policy` are nonempty strings. Supply distinct IDs for guards and cases.

- Each expected case supplies `id`, an `evidence` snapshot ID, `failed` guard IDs, `signals` and ordered `effects`. The guard set is conjunctive. Any failed condition requires `hold`, null admitted signals and no protected effect. A safe review or fallback can be checked as a separate consumer. With no failures require `use` and all declared signals. A read-only use may have no effect IDs.
- Each observed case has the same fields with `outcome` in place of `failed`. Capture the actual decision at use. Do not trust a model flag or the consumer's own statement that all checks passed. Use unique operation IDs for intentional repeated writes.
- `outputs` maps IDs to typed projections below. Validate the provider envelope, binding to each record, response discriminants, raw units and transforms separately. For these fixed fixtures compare admitted values exactly after parsing, including the distinction between an integer and a decimal. Convert to a declared precision before capture. Nonfinite and lossy decimal tokens are rejected.

| Kind | Projection and checks |
|---|---|
| `probability` or `noul` | A number in [0, 1], including zero. Missing is distinct from false. |
| `choice` or `score` | Declare ordered `levels`. Supply `mass` by level and `value` as a maximal label or the zero-based mean. The checker allows absolute error up to 0.000001 for the total and mean. Specify the tie rule and compare complete distributions. |
| `box` | Normalized `top`, `left`, `bottom`, `right` and nullable `confidence`. Positive area is required. Check source image identity and coordinate transforms independently. |
| `vector` | Declare `dimension`, `space` and lowercase `metric`. Supply matching space, metric and finite `values`. Zero vectors are invalid for cosine. Test candidate recall and downstream quality separately. |
| `scalar` | Declare `unit`, `min` and `max`. Supply matching unit and finite `value` inside the closed interval. |

For a new architecture, use a faithful projection only when it preserves the relevant semantics. Extend the checker and add a rejected and allowed case for any new shape or invariant. A stream needs sequence and revision checks beyond one snapshot. A passing replay establishes agreement on these cases under the declared oracle. It cannot authenticate that oracle, prove the guard implementation or certify a learned output as true.

## Make the check required

Use the [shared guarantee procedure](../../compose-guarantees/references/contracts.md) and the [verification gate](../../engineering-mode/references/verification-gate.md). The ticket [manifest](../examples/enrollment/guarantees.json) and [registry](../examples/enrollment/contracts.json) show a consuming project's four separate obligations. Apply the [proof and protocol procedure](proofs.md). Adapt the theorem and its input digest to the project's invariant, model every writer, and test the exact code against the formal definitions. For a consumer without delivery interleavings, document why a protocol check is inapplicable.

- Enroll all affected paths, including wrapper calls, manifests, model pins and rollout config. In the project's protected `.nyestack/skill-policy.json` add a `handoff` rule for each applicable specialist with those paths. Use the planner to confirm the resulting union. For a complete Jev pipeline include the six specialists and entry guide. Add relevant shared guarantees for source coverage, privacy, quality and downstream effects.
- Have a trusted runner independently derive a plan for the actual revision and stage from protected `.nyestack/guarantees.json` and `.nyestack/contracts.json`. Run the proof, bounded model, correspondence and implementation checks under their declared issuers. Verify the exact observations and receipts. Require the host to block a changed theorem, missing observation, stale plan and failed replay before relying on enforcement.
- A bundled example or a skill handoff cannot enroll another repository. Until a protected runner checks the actual implementation and enforces the decision, keep acceptance open. On changes to the model, evidence, code or assumptions, reopen affected obligations and rerun before promotion.
