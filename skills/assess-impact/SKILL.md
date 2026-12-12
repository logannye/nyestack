---
name: assess-impact
description: Assess compatibility and downstream consequences of a change beyond its direct call sites. Use for shared APIs, persisted formats, event schemas, lifecycle changes, or rollouts with overlapping versions.
---

# Assess downstream impact

Describe the smallest behavior that changed. Follow it to actual consumers, including readers of queued messages, saved records, caches, exported artifacts, and separately released clients. Check when each consumer reads the value and which pinned dependency or schema defines its interpretation.

Identify the assumption that carries the compatibility claim. Translate it into an observation a real consumer could make. For a public or persisted interface, list producer/reader combinations that the deployment sequence, rollback, retention policy, or support window permits. Include replay from old data when relevant. Restrict the matrix to combinations that can occur.

Start with the combination whose failure would matter most. Exercise the released reader, writer, decoder, or public entry point on a representative saved fixture or compatible synthetic equivalent. Record the producer version, reader version, data shape, and observed outcome. Follow a failure to the actual consumer consequence. Treat an unavailable external client as an open compatibility question with a concrete resolving check.

For a newly added enum value, a new reader can still read previous records while a supported rollback reader rejects a record emitted by the new writer. Test that direction if new records survive rollback, even when the current repository has migrated every call site.

Report confirmed impacts, cleared combinations and their evidence, unresolved material consumers, and the cheapest change or release ordering that would address an observed incompatibility.

For a changed producer, inventory reads, writes, transfers, capabilities, emitted effects and properties relied on by other components. Include consumers whose code stayed fixed. Check the [joint observations](../compose-guarantees/references/systems.md) on the combined tree.

For a closed set of plain Python files with simple absolute imports, [collect the union of imports](scripts/collect_imports.py) from the base and the combined candidate. Install `engineering-mode` alongside this skill. Treat dynamic imports, generated files, external packages and unsupported inputs as unresolved until a trusted build inventory covers them.
