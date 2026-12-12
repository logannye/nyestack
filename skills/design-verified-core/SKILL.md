---
name: design-verified-core
description: Isolate a critical decision or state transition behind a small, verifiable interface. Use when designing a new algorithm or extracting existing decision logic from clocks, storage, network calls, or framework code.
---

# Design a verified core

Choose one decision whose wrong answer would matter. Read the callers first. Identify the input they can actually supply, the outcome they rely on, the valid reasons to reject a request, and the state or effects they expect to change.

## Draw the boundary

1. Put the decision in a small function over explicit values. Leave reading time, fetching state, authenticating callers and committing effects at the boundary. If order, time or policy version affects the result, pass it in. For existing code, capture representative old outcomes and investigate differences before changing behavior.
2. Write a predicate for the accepted inputs and each possible result. Clarify what callers must establish, what the boundary validates, and which facts depend on infrastructure. Match the actual arithmetic, units, exceptional cases and termination behavior. Check a reachable example for every important branch, including refusal.
3. Pick a supported verifier that can check the core the product executes. Link the runtime entry point to the checked source or generated artifact. If using a separate specification, state how correspondence is established. Identify where a parser, compiler, library contract, runtime or storage guarantee is trusted.
4. Run the check on the actual implementation when available. On an isolated copy, change a decision at a meaningful boundary and confirm which obligation fails. Restore and rerun. Separately exercise the public entry point to catch integration mistakes such as swapped arguments, unit conversions or a bypassed check.

For a quota decision with nonnegative counts, require approval exactly when the request fits the remaining allowance. Compare against the remaining allowance using arithmetic valid for the runtime. With limit 10, used 7 and requested 3, approval must succeed. A strict comparison loses this case. Two concurrent approvals can still overspend if the service commits both against the same stale snapshot. Give the storage operation its own obligation.

Use a type to carry a proved precondition only as far as its premises remain true. Bind a checked state to the exact immutable input or generation it covers. Inspect every way to create or change it, including unchecked conversions and deserialization. Pair a legal consumer with one that tries to skip validation. Check the compiler's diagnostic and location for the forbidden use. Separately test the constructor's arithmetic and invalidate the state on a changed premise. The type checker cannot establish the business predicate inside a constructor by itself.

Hand off the interface, theorem, checked revision, evidence and rerun command. List boundary assumptions with their enforcement sites, and any caller-visible behavior still unverified. For design-only work, identify the proposed obligations and leave their status open.
