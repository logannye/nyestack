---
name: review-readability
description: Review a confusing code path by tracing one value, its owner, and its possible mutations. Use for maintainability reviews and proposed simplifications where future contributors could misread behavior.
---

# Review readability

Choose a question a new maintainer actually has to answer. “Which component can change a queued job's deadline after submission?” is more useful than “Is this module clean?”

1. Start from a real caller. Trace one representative value from construction through validation, storage, mutation, and final observation. Locate writers reached indirectly through callbacks, retry handlers, or background jobs.
2. When an unfamiliar reviewer is available, give them the question and the normal entry point. Ask for their predicted answer and supporting locations before showing the trace. Record any missed writer, mistaken ownership, or misleading name. If conducting the review alone, label the difficulty you identified as your own assessment.
3. Propose the smallest change that resolves the observed confusion. Consider reducing mutable scope, choosing a domain name, or consolidating duplicated decisions. Identify any guarantee a candidate wrapper provides, including validation, resource lifetime, or a usable test boundary.
4. Before a structural rewrite, pin a normal caller and a recovery case with `check-refinement`. Name the decision, mutation or forwarding step that can disappear. After an authorized refactor, replay both cases and ask the same reader question from the same entry point. Show which locations or decisions the reader can now skip. Fewer lines alone establish little. In a review, supply the locations and the proposed change for inspection. Use reading time as context when useful.

Report the question, the documented or observed misunderstanding, the evidence for the actual answer, and what would make that answer easier to discover. For the deadline example, a successful review identifies both the retry handler and the scheduler as writers, and preserves the adapter that rejects invalid timestamps.
