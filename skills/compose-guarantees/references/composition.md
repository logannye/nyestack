# Test the implication between contracts

Start with the existing guarantee ID and protected statement. Keep a small table with one row for each material dependency. Capture the consumer requirement, providing operation, matching condition, independent check and invalidation trigger. Preserve the evidence at its actual strength.

## Choose the question that can expose a gap

| Question | Decisive check |
|---|---|
| Can a producer give a legal answer that breaks a consumer? | Look for an admitted input and producer result that falsify the consumer precondition. Include errors, boundary values, rounding, units and supported old versions. |
| Can somebody invalidate a true fact before it is used? | List the intervening effects. Show that each preserves the fact, or validate it atomically with the protected effect. Recheck unmodeled paths. |
| Do local limits combine into a global bound? | Bound the sum or overlap at the same instant. Account for queued work, retained buffers and duplicated attempts. Check the actual integer width. |
| Can all components wait forever? | Exhibit a bootstrap step, a strictly decreasing measure or a joint progress proof. Name fairness and availability assumptions. A local response promise can hold without ever being triggered. |
| Does a legal execution still exist? | Supply a reachable successful trace and a required rejection. A disabled feature can satisfy a prohibition by preventing all useful work. |
| Can the same privileged fact be used twice? | Check issue, consumption, revocation and retry at the authority. A typed handle can be copied or replayed outside the language boundary. |
| Does a protected result survive the built and deployed configuration? | Identify the actual entry point and artifact, then test the adapter or prove refinement. Check environmental predicates with independent observations. |

For a solver check, first establish that the intended inputs and important branch conditions are satisfiable. Seek a model of the actual premises with the required conclusion negated. Interpret a satisfying assignment as a candidate counterexample, an unsatisfiable result within its exact theory and bounds, and an unknown result as unresolved. Never replace an original guarantee with a narrower one simply to pass.

Logical implication alone can hide circular support. Distinguish the graph of CI jobs from the graph of facts used in the argument. For an inductive safety claim, establish the initial state and preservation under every allowed transition. For progress, identify what actually initiates the chain. If an assumption depends on this same conclusion, replace the circular appeal with a separately checked joint argument or leave it open.

## Example of a useful rejection

Three services A, B and C initially start independently. Their owners add waits for C, A and B respectively. Each promises to start after its dependency is ready. With all three edits, no service has to start. Require an independent bootstrap route or a protocol proof that rules out permanent waiting. Retaining A's dependency on C for later operations can be valid if A can safely publish initial readiness without C. Check what readiness promises to a caller before allowing that repair.

A diagnostic should identify the actual wait declarations and the affected startup configuration, show the loop, state the missing initiating action and give the exact replay command. Avoid a blanket ban on cycles in a call graph. A service that recovers by fallback needs evidence for that path and the safety of its degraded behavior.
