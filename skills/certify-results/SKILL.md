---
name: certify-results
description: Design and check independently verifiable evidence for results produced by a search algorithm, optimizer, external solver, or heuristic. Use when a consumer needs a trustworthy acceptance decision for each candidate.
---

# Certify a computed result

State the claim the consumer needs for a particular input and candidate. Decide what compact witness would let a simpler checker establish it. The producer may be complex or nondeterministic. The checker should decide acceptance without consulting the producer's conclusion.

Use `solve-constraints` for satisfiability or a checked refutation and `certify-optimization` for matched objective bounds. A failed attempt to find a witness leaves feasibility open.

## Build the acceptance check

1. Define the input, candidate, certificate and options that change the meaning of the claim. Bind verification and consumption to the same immutable input, candidate and policy version. If using digests, specify canonical encoding, trusted retrieval and digest assumptions. Never accept a producer-supplied digest without checking what it identifies.
2. Write the soundness obligation as `check(input, candidate, witness) = accept ⇒ claim(input, candidate)` for **every** candidate and witness in scope. Validate decoded sizes, ranges, references and arithmetic. A checker error, timeout or unsupported encoding must never authorize a result. If possible, machine-check the implication against the checker that actually runs. For a separate model, identify the remaining implementation correspondence obligation.
3. Run the consumer's real acceptance path. Show a valid witness is accepted. Tamper with the candidate, remove a witness step and replay a certificate against a changed input where the claim is false. On an isolated copy, omit a decisive validation and determine whether the proof or a negative case detects it. Report exactly which check caught it.

For a route finder, a list of edge IDs can witness that the exact proposed route connects the requested endpoints within budget. Resolve each edge in the supplied graph, check direction and adjacency, match the proposed route, and sum its costs without overflow. Reduce the budget below that sum and replay the original witness. Acceptance would be a soundness failure. A feasible route alone tells the consumer nothing about whether a cheaper route exists.

Record the checker revision, invocation, accepted theorem, trusted decoding and input binding, and observed controls. Distinguish soundness from witness completeness, the producer's ability to find a witness, and service availability. Rejection alone does not establish that no solution exists.
