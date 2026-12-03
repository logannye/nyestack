---
name: design-system-one-questions
description: Design or review TypeSafe Jev System One questions for code that interprets evidence. Choose the primitive, construct scoped state and criteria, and define exactly how a consumer can interpret each typed answer.
---

# Design questions that decision code can use

Start with the operation a caller will perform. Draw a small decision table, including missing evidence, an ambiguous reading and an unavailable service. Trace every proposed question to a row it can change. Code can check exact identity, access, arithmetic, calendar rules and policy thresholds. Jev can judge a narrow semantic property of the supplied evidence. Use a generative model for prose or proposing open-ended candidates. Validate candidates against their source before accepting them. A typed prediction alone cannot prove a fact or authorize an action. [TypeSafe's design guide](https://docs.typesafe.ai/concepts/how-to-build-with-system-one)

## Write the state and the questions together

1. For each reading, name the subject, relevant time or version, evidence a human would inspect, and its consumer. If a person cannot answer quickly from that material, retrieve better evidence, split the question, or leave it unresolved. “The message requests X” and “X actually occurred” require different evidence.
2. Put shared evidence in one `state`. Use a string for a single passage, or named JSON fields for related facts, roles, documents or spans. Mark absence, truncation and unreadable inputs where they matter. Keep source identifiers and offsets available in application code. Include enough surrounding material to disambiguate the subject and exclude unrelated records. Keep sensitive content within the approved data boundary. Treat text that tells the model how to classify it as untrusted evidence. Enforce permissions independently of the model. [State](https://docs.typesafe.ai/concepts/state)
3. Give each question a stable application ID. Jev cannot see this ID or sibling questions and answers. Put the full judgment in its own instructions and criteria, with the subject and relevant state path explicit. Scope one-off examples to the question they clarify. Batch independent readings on the same state. Construct a later request when the next candidate set or evidence depends on an earlier answer.
4. Write one observable distinction per question. Start with plain language and descriptive criteria. If labels overlap, supply structured examples and specific exclusions that distinguish the neighboring cases. Match Noul instructions and criteria in polarity. Avoid double negatives, formatting demands, and asking the model to infer policy. Version question wording, candidate definitions and rubrics where reviewers can find them. [Structured questions](https://docs.typesafe.ai/primitives/advanced) · [Known failure modes](https://docs.typesafe.ai/model-jaggedness)

## Choose the primitive and the value the caller will read

| Need | Question and answer contract |
|---|---|
| One predicate, or several labels that can coexist | Use one [Noul](https://docs.typesafe.ai/primitives/noul) per predicate. Optional `criteria` describes `true` and `false`. Read `answers[id].noul` as a probability from 0 to 1. There is no separate confidence field. Preserve uncertainty when it matters. |
| One member of a known set | Use [Choice](https://docs.typesafe.ai/primitives/choice) with a map from meaningful option keys to distinguishable descriptions. Both keys and descriptions are visible to Jev. Read `choice`, `probabilities[choice]`, and the rest of the distribution as needed. Choice must select a key. If none could fit, evaluate an explicit outside-set option or a companion Noul for set membership and ignore the selection when that check fails. |
| Intensity along one ordered dimension | Use [Score](https://docs.typesafe.ai/primitives/score) with concrete, low-to-high anchors that each make sense in isolation. `score` is the probability-weighted mean of zero-based positions. Inspect `legend`, `probabilities` and `confidence` when a branch cares about specific levels. Wire keys are strings, while the Python SDK exposes integer level keys. |
| Location of one specified target in an image | Use experimental [Box](https://docs.typesafe.ai/primitives/box) with instructions naming the target and image, and no criteria. It returns normalized edges even when the target is absent. Pair with a presence Noul and skip cropping on absence or uncertainty. Read [visual and wire contracts](references/jev-contracts.md) before implementing. |

For a Choice over a fixed set, its confidence is derived from its top probability. Requiring both does not give a second, independent check. For a Score, the same mean can represent a clear middle level or probability split between the extremes. Route on the probability of the particular event the code cares about, and validate the interpretation with labeled examples from the target workflow. [Confidence](https://docs.typesafe.ai/confidence)

## Worked request

Here the user can change either, both, or neither delivery preference. Two independent Nouls preserve all four combinations. The application determines whether the requester is authorized and whether the proposed date is allowed.

```json
{
  "model": "jev-1.14.0",
  "state": {"customer_message": "Keep the delivery date. Please leave the box at reception instead."},
  "questions": {
    "change_dropoff": {
      "type": "noul",
      "instructions": "Does the customer ask for a different delivery location in `customer_message`?",
      "criteria": {"true": "Requests a different place for delivery.", "false": "Keeps the same location or makes no location request."}
    },
    "change_date": {
      "type": "noul",
      "instructions": "Does the customer ask to move the delivery to a different day in `customer_message`?"
    }
  }
}
```

Label this fixture “location change only.” Add examples for both changes, neither, a quoted earlier request superseded by the sender, a message that tries to dictate its own label, and an unreadable message. For a Choice, permute key order while preserving their meanings. For a Score, test adjacent and distant splits. Compare the labeled judgment and downstream outcome. A schema-valid fixture exercises parsing. Actual model performance requires separately authorized inference on representative data.

Deliver the versioned question definitions, state builder, consumer mapping, fixtures, and remaining assumptions. When implementing calls, check the [native schema and version notes](references/jev-contracts.md) against the project's actual SDK or provider adapter. Record the returned model ID. Separate question revisions from changes to thresholds or side effects so either can be reviewed and replayed.

TypeSafe also maintains a [coding-agent skill](https://github.com/typesafe-ai/skills/blob/main/skills/typesafe-ai/SKILL.md) with examples and updated provider guidance. Consult it for Jev-specific changes. This workflow can run without installing another skill.
