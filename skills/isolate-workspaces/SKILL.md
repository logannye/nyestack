---
name: isolate-workspaces
description: Create, reset and expire independent development or test workspaces for concurrent workers. Use when processes, backing services, asynchronous jobs or test data can outlive a checkout or interfere across tasks.
---

# Give each worker an isolated workspace

Trace one real operation from the worker's entry point through the background job to its final effect. Inventory everything mutable on that path, including test accounts, database rows, queues, ports, object keys, temporary files and callback destinations. A separate Git checkout isolates source edits. Services and consumers need their own boundaries. Reuse immutable inputs and compatible shared build caches where appropriate. Keep a process from mutating another worker's artifacts.

## Implement the lifecycle

Use the project's existing sandbox, service adapters and credentials. Supply one reproducible entry point with create, reset and expire operations when implementing the lifecycle is in scope. Document the supported commands and their results.

- **Create.** Record the workspace identity, owner, generation, source and fixture revision, resource addresses, readiness check and expiry. Bind credentials and resource access to that scope. Give background jobs the same scope through completion. Route external effects to authorized test recipients. Exercise a denied cross-workspace operation and a successful in-scope operation.
- **Reset.** Check ownership and generation. Stop or fence old work, then reinitialize only the named resources from the recorded fixture. A late callback from the old generation must be harmless even when its object ID has been reused. Preserve requested evidence outside the reset boundary. Repeat the command and verify a clean, usable starting state.
- **Expire.** Reclaim only owned, disposable resources after the lifecycle's agreed release or lease condition. Check the current generation and renewal at the point of reclamation, so a delayed expiry cannot remove a reassigned workspace. Preserve needed failure evidence and shared state. Demonstrate reclamation of an abandoned workspace, continued service for a live neighbor and the observable result of a repeated expiry. Report inaccessible resources as outstanding.

## Exercise the boundary

Give two workers identical local object IDs but distinguishable values. Queue a job in each. Reset the first while its old job is still pending, then deliver the delayed work and finish the second. Read both outcomes and deliveries independently. Check that a caller cannot switch scope just by supplying the other worker's identifier. Recreate an expired name if names can be reused and replay the old cleanup request. Record command, revision, identities and retained evidence, omitting secret values. A test against substitutes establishes only the behavior exercised by those substitutes.

If no safe environment is available, spell out the proposed resources, operations and outstanding checks. Separate a tested local namespace from isolation actually enforced by a deployed service.
