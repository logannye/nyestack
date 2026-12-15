---
name: compose-system-one-workflows
description: Compose System One outputs into workflows. Use for batching and staging Jev questions, routing uncertain readings, ranking candidates, combining learned features or consuming streams and representations.
---

# Compose model outputs into a workflow

Apply `build-with-system-one` first. Work from the actual model interface. Use `verify-contracts` to state what the application must do for every permissible reading, even when a model is wrong. Track which evidence revision and which producer each consumer accepts.

Start with the outcome the caller needs. Identify the source evidence, admissible outputs, downstream actions, and a useful result for missing or ambiguous evidence. Draw the steps from input to action. Mark which are deterministic, which need a judgment, and which change state outside the process. Put exact lookups, arithmetic, authorization and writes in code. If the caller needs prose, use a separate generator for that step. [TypeSafe's architecture guide](https://docs.typesafe.ai/concepts/how-to-build-with-system-one)

## Choose the order of work

Make one row per operation with its inputs, dependencies, output, consumer and failure path. Run a check that protects **every** item before any path can bypass it. For example, a risk check confined to low-confidence tickets only screens those tickets. If every ticket needs screening, compare the set of intake IDs against risk results and explicit failures, including clear department choices. [Support triage](https://docs.typesafe.ai/cookbooks/n8n_support_triage)

When an encoder feeds an index, validate the model revision, metric, normalization and dimension as one compatibility rule. With a learned combiner, preserve the order, scale and missing-value convention of its training features. A missing required feature must take the defined failure path. For a revisable stream, define when to emit, replace, retract or expire a result. Key updates by subject and revision. Guard against late writes overwriting corrections.

## Decide which Jev questions share a request

For every question, record its stable key, the object and evidence it reads, and who consumes its answer. Batch questions that can each be answered from the same state. A question cannot inspect a sibling's answer. Give each question sufficient context, or put shared definitions into named state fields. When all candidate questions are known, ask branch-specific ones speculatively and discard answers for branches not taken. When a prior answer determines the target, evidence, candidate set, or meaning of the next question, let code construct a new request.

If the later stage needs a costly fetch, image, generator, or human, consider screening first using a smaller state. Define what happens after a clear yes, a clear no, and an unsettled reading. Measure missed eligible cases and the proportion that reaches the expensive stage. With many independent inputs, limit concurrent requests and preserve input identity and ordering as the caller requires. Compare full-workflow requests, question count, tokens, tail latency, review volume, and correct completions. Additional questions and retries still consume resources. [Speculative fan-out](https://docs.typesafe.ai/patterns/fan-out) · [Noul screening](https://docs.typesafe.ai/patterns/noul-screen)

## Turn readings into a decision

- **Closed candidates.** A Choice picks from the offered set even if every candidate is wrong. When absence is possible, pair it with a Noul about whether *any candidate in this set* fits. Give both questions the same catalog. When the winner must qualify individually, test that ID's eligibility. Check the probability for the actionable option. Preserve a clear miss separately from ambiguity. [Companion Noul](https://docs.typesafe.ai/patterns/companion-noul) · [Probability routing](https://docs.typesafe.ai/patterns/probability-routing)
- **Ordered judgments.** A Score is a weighted mean of zero-based levels. When the policy depends on crossing a particular level, sum the probability of the levels on the relevant side. Two distributions can have the same mean but different tail risk. Adjacent levels can straddle the policy boundary even when reported confidence is high. Document direction and endpoints. For a composite, define weights in code and normalize different scale lengths where comparison requires it. Keep mandatory conditions separate from a compensating weighted sum. [Confidence routing](https://docs.typesafe.ai/patterns/confidence-routing) · [Composite scoring](https://docs.typesafe.ai/patterns/composite-scoring)
- **Policy and effects.** Use validated answer IDs, types, evidence identity, and versioned policy in a deterministic reducer. Handle missing keys, unavailable providers, and stale inputs explicitly. A failed request provides no probability reading. Keep the proposed action separate from execution. Enforce permissions, preconditions, and duplicate protection at the action boundary. Replay or retry a decision without repeating a committed side effect. Treat questions evaluated independently on shared evidence as potentially correlated. Multiplying their probabilities requires a separate statistical justification.

For example, a library can shortlist archive boxes and ask which box most likely holds an item. A certain-looking Choice alongside a clear catalog miss should leave the request unassigned. When the selected box qualifies, code can fetch its manifest for a second-stage question.

## Test the flow at its public boundary

Replay representative typed responses through the actual reducer. Exercise a confident choice outside its domain, a split distribution at the action boundary, missing evidence, and a timeout followed by a retry. Change an irrelevant speculative answer and verify the action is unchanged. Where the decision triggers a write, verify a repeated delivery cannot repeat that write. Test the pinned model and question design separately on representative labeled cases before claiming the composed system is accurate. Keep synthetic branch tests, empirical model quality, and operating costs distinct.

Use `verify-protocol` for interleaving. Test update A, correction B, then A's delayed reply, with an independent readback after each commit. Remove the revision guard in isolation and require the test to detect the overwrite. For multiple owners use `compose-guarantees` to check the joint result. Use `maintain-proofs` when a premise changes, including storage atomicity.

Deliver the request stages and dependencies, the uncertainty and failure routes, the deterministic rule and evidence behind each consequential action, and the tests or open release checks. Consult [the recipe guide](references/recipes.md) for extraction, large taxonomies, image workflows, or agent integrations.
