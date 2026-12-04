---
name: design-concurrency
description: Use when distinct legitimate requests, workers, or processes compete to update overlapping state. Test the shared invariant under a conflicting schedule. Duplicate delivery of a single logical request also calls for design-retries when present.
---

# Protect a shared invariant

Write the forbidden final state and the outcomes each caller is allowed to see. Identify distinct logical operations. Duplicate delivery of one request has its own retry contract. Here the question is what happens when two legitimate requests compete.

## Choose the enforcement point

Inventory the writers, keys they own, reads that drive a later write, and the actual store and isolation settings. Partition independent state when each owner can uphold its own invariant. For a shared limit, locate the instant at which the decision becomes authoritative. Choose an enforcement mechanism that spans all participating writers, such as a conditional update, uniqueness constraint, transaction, or single writer. Account for failure, conflict, and retry outcomes exposed to callers.

## Exercise a conflicting schedule

Start with a state where one more update can succeed. Use independent clients against the real storage mechanism in an isolated test environment. Coordinate their attempts at the disputed point using barriers or controllable hooks when possible. Record responses, committed state, and any externally visible effects. A series of uncoordinated passing runs gives weaker evidence about the intended interleaving.

For the last seat at an event, issue two different reservation requests. Exactly one may commit. The other must follow the declared conflict path. If independent events are promised progress, hold that contention open and exercise a reservation for a different event.

Report the invariant, enforcement point, storage configuration, schedules exercised, and remaining assumptions. Identify a simulator or mock explicitly when the production storage semantics were unavailable.
