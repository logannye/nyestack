---
name: enforce-architecture
description: Turn a module, process, or write-ownership boundary into an executable repository check. Use when independently developed changes must obey a dependency direction, use a designated adapter, or preserve an acyclic graph.
---

# Make an architectural boundary enforceable

Find one decision that every feature author would otherwise have to get right. Trace a real caller through the intended API. Name the harm if another path is used and show a legitimate use that must remain possible. A directory drawing alone cannot tell you whether an agent can still import the implementation or write directly to its storage.

1. **Make the supported path ordinary.** Prefer a package export, type, process boundary or capability that makes the illegal operation unavailable to ordinary callers. Put one working example at the point agents copy. Respect the project's explanatory comments. A comment can explain an invariant while a check enforces it.
2. **Check at the layer that sees the violation.** Use the project's compiler, dependency graph, architecture test or linter. Distinguish a forbidden direct edge from forbidden reachability through other modules. Resolve aliases and re-exports as the build does where relevant. For a write restriction, establish whether all writers actually pass through the checked interface. Record blind spots such as dynamic loading or an out-of-process writer.
3. **Test both the rejected and the allowed case.** In an isolated fixture, introduce a prohibited dependency or operation and its nearest legal neighbor. Run the real entry point on both. Confirm the diagnostic identifies the source, the offending edge or path, and a supported fix. When two branches can introduce a cycle together, run the whole affected graph on the combined tree. A branch diff can select the job while the job inspects unchanged transitive dependencies.
4. **Introduce the rule with evidence.** Inventory current violations. If an immediate cleanup is impractical, prevent new violations while naming precisely which existing ones remain and who owns them. Check an existing exception cannot hide a new occurrence. Test suppressions and policy changes separately when they can weaken a required gate. A CI annotation is advisory until the repository actually blocks on it.

For example, suppose a desktop renderer may call an IPC client but cannot load the main-process storage driver. A shared helper that re-exports the driver can violate that promise without a direct renderer-to-driver import. Exercise that path and an allowed renderer-to-IPC call before adopting the rule. A static dependency check still leaves runtime latency to a benchmark.

Return the protected boundary, the command and tested candidate, the rejected and allowed cases, what remains unchecked, and whether enforcement is local, advisory, or required.

For runtime permissions use `enforce-authority` at the point of effect. Check recipient-visible outputs separately with `protect-data-flow`, including diagnostics produced by an authorized operation.
