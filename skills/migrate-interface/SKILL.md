---
name: migrate-interface
description: Plan or carry out the replacement and retirement of an API, schema, or serialized format. Use when callers, stored records, independently released clients, or rollback paths may span interface versions.
---

# Migrate an interface

Identify the old contract, its replacement, and who controls each consumer's release. Look beyond source references to persisted records, queued messages, restores, generated clients, and external integrations where those are part of the supported surface.

**For coordinated internal callers**, update the callers, their public behavior checks, and the implementation as one landable change or an ordered series. Remove the obsolete path when the project can account for every affected caller.

**For independently released consumers or durable data**, write down which version pairs must work during rollout and rollback. Introduce compatibility only for those combinations. Order changes to readers, writers, and any backfill using the supported release sequence. Specify how to resume an interrupted conversion and what a restored backup requires. Use released clients or representative old records to exercise the promised combinations.

Define retirement evidence before removing support. A completed migration, an expired client support window, or measured adoption can supply it. Note blind spots in adoption signals. If the only available evidence is an empty repository search, the status of external callers remains open.

For example, a new reader may accept both a legacy scalar and a structured value. Before turning on the new writer, check whether a rollback would expose that structure to an old reader. Deliver the deployment order, tested combinations, recovery path, and explicit retirement condition, or the results of those steps if implementation was requested.
