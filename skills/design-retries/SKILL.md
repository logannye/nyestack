---
name: design-retries
description: Design or review retry safety for a state-changing command, job, or external request across duplicate delivery, ambiguous acknowledgments, crashes, and restarts.
---

# Design retries around the logical request

Specify what distinguishes a retry from a new intended operation. Define the key's owner, scope, retention window, and relationship to the payload. Give a caller an explicit outcome for conflicting payloads under one key and for a retry after the supported window expires.

Trace durable state and externally visible effects in order. Identify who owns each transition, where competing attempts are claimed atomically, and what evidence a restarted worker can read. Map the meaningful interruption points, particularly external success followed by loss of the reply or failure of the local commit. Choose recovery from observable state. If the external system supports deduplication or querying by operation identity, verify its semantics and retention against the promised window. If an earlier outcome cannot be resolved, expose the ambiguity and define reconciliation before issuing another irreversible effect.

In an authorized test environment, exercise repeated delivery, interruption after the effect, and resume. Observe the effect at its recipient. Also submit a fresh key for a genuinely new request and try the original key with conflicting input. Compare all outcomes with the declared policy.

For an invoice submission, simulate a provider recording the invoice and losing the reply. A retry should recover the original receipt if that is the service guarantee. When the provider cannot retrieve or deduplicate that submission, document the uncertain outcome and recovery path.

Hand off the request contract, observed effect counts, restart behavior, provider assumptions, and any remaining uncertainty.
