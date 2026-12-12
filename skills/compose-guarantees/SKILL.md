---
name: compose-guarantees
description: Decide whether separately owned changes or conditional proofs jointly establish a product guarantee. Use to divide a critical change among agents, check shared assumptions across components, or find failures that survive local checks. Skip independent edits and single-function proofs.
---

# Establish the shared guarantee

Start with one caller, one observable promise and the smallest execution that would refute it. Keep the original promise fixed while evaluating changes. For a design, label unperformed checks as proposed. Guide selection grants no authority to merge or deploy.

## Settle ownership before dispatch

1. Identify all affected producers and consumers with `map-guarantees`. Find the actual authority for the shared decision, including background writers, old clients, generated code, flags and repairs. Separate edits happening on different branches from operations that can interleave at runtime.
2. For split ownership use `coordinate-workers` to assign the parts. For each part specify the inputs it must accept, the effects it may produce, the state it must leave alone and the promised result or progress. State who establishes each assumption, at what instant and for how long. Include units, bounds, failure behavior and supported versions when relevant. Keep the common contract, oracle and relaxation decision under separate review.
3. Prefer a representation that prevents the failure. Examples include a validated type with controlled constructors, a transition available only to the current owner, or a conditional write at the authoritative store. If several agents need to spend the same capacity, allocate disjoint budgets with a checked sum or coordinate admission. Separate files alone do not establish independence.

## Check the whole argument

Trace each required premise to an enforced construction, a checked provider guarantee on the same subject, or an explicit environmental assumption. For every link, show why the provider's actual result suffices in the consumer's units, time window, ordering and version. A matching name or two passing jobs cannot establish implication.

Ask whether **all local claims can be true while the caller still loses**. Look for an unreachable success case, omitted writer, stale fact, incompatible version, shared resource, unaccounted effect or circular dependency. Exhibit at least one reachable permitted behavior and try to violate the global promise. Follow [the composition checks](references/composition.md) for a contested premise or joint proof. A logical cycle needs a justified argument, such as induction with a base case. Some executable protocols contain perfectly sound cycles.

Use `verify-contracts` for theorem scope, `check-refinement` for replacements and compatible histories, and `verify-protocol` for interleavings and progress. Check the implementation link separately. A witness in an abstraction needs a feasibility check. A missing proof is unresolved. A feasible violation refutes the stated guarantee.

## Make it repeatable

Use the [contract registry and verification command](references/contracts.md) for enrolled projects. The trusted planner selects affected consumers and their providers. Choose the evidence each claim actually needs. A formal proof, an exhaustive bounded check, a test, an independent observation and a performance measurement answer different questions. Require a separate implementation link for a model claim. Check real performance on a fixed workload with `measure-performance` before reporting a measured gain. For changed rollout assumptions use `monitor-assumptions`.

For a cold start or additive resource bound, [the Lean example](references/Startup.lean) establishes the mathematical implication under explicit hypotheses. Verify the actual dependencies or allocations independently. Use a local negative control and a valid alternative before enrolling any new observer.

For a dataset refreshed from changing sources, [check one observed history](references/systems.md#check-a-derived-view) against both the independent inventory and the required readbacks. A perfect refresh over an incomplete feed can still give the wrong answer.

## Close the decision on the combined change

Recompute the affected assumptions and effects across the whole candidate, including unchanged dependents and allowed rollout combinations. Reuse evidence only when its premises and checked inputs still match. Hand changed premises to `maintain-proofs`. Preserve independence for unaffected work.

Require a check that fails on a plausible joint defect even when all local checks pass. Exercise a nearby legitimate alternative. Record the property, witness or proof, evidence kind, implementation link, trusted assumptions, uncovered paths and exact rerun. Give the smallest repair and owner. Pass the joint obligation to `gate-integration` for an enrolled decision. When the check is advisory, say so. A missing or inconclusive required check keeps the affected decision open.

For [systems checks and independent attestations](references/systems.md), map observed effects to consumers, account for peak live resources through cancellation, and verify each required implementation link. Missing observer coverage leaves the affected guarantee open.
