---
name: derive-amortized-bounds
description: Prove a total cost bound across an operation sequence using charges or a potential. Check restart costs, boundary terms and competitive ratios against an offline optimum.
---

# Account for every operation in the sequence

Fix the legal initial states, requests, allowed responses, unit of cost and final obligations. Specify who chooses the requests and when. An amortized bound applies to **every** permitted sequence. An expectation over an input distribution needs a [probability argument](../prove-probabilistic-bounds/SKILL.md).

## Build the accounting argument

1. **Assign charges.** Map each unit of work to a budget slot. Prove injectivity or bound the number of charges per slot. Name what creates fresh credit after a reset, rebuild or rollback. Include setup, auxiliary operations and unfinished work.
2. **Alternatively use a potential.** With actual cost cᵢ and potential Φᵢ after step i, prove cᵢ + Φᵢ − Φᵢ₋₁ ≤ bᵢ on every allowed transition. Then total actual cost is at most Σ bᵢ + Φ₀ − Φₘ. Bound the initial credit and lower-bound the final potential. Test a prefix that stops immediately after an expensive operation. If workers split the sequence, match the exact states at their boundaries.
3. **For a competitive ratio**, compare the same request sequence under the allowed starting configurations, information, moves and terminal costs. State which parameters the constants in cost ≤ ρ OPT + β may depend on. For an upper bound with ρ ≥ 0, comparison against any *particular* feasible offline run may be too weak. Prove the inequality against every legal comparator or use a valid lower bound on OPT. For a refutation, a sufficiently cheap feasible comparator suffices.
4. **Attack the busiest slot.** Repeat a prefix that consumes the same credit. Check the claimed inequality independently and keep the first violating trace. Send a missing invariant to [auxiliary lemma synthesis](../synthesize-auxiliary-lemmas/SKILL.md). Report the exact sequence, accounting identity and unresolved work in the [computer science guide](../engineering-mode/references/computer-science.md).

## When a sorted result costs too much

Run `python3 -IB scripts/example.py` here. The [example](scripts/example.py) follows [Mundhra, Algorithm 2.1, p. 6](https://arxiv.org/pdf/2504.16393v1#page=6). A scan advances while the list entry is at most the new sum. Each row restarts at a saved insertion index.

For X = (0,1,2,3) and Y = (0,4,8,12), row starts are 0,0,1,2 and ends are 3,7,11,15. The advances telescope to the final displacement **plus** all restart distances, giving 15 + 3 + 6 + 9 = 33. The output is exactly 0 through 15. Successful comparisons alone exceed the limit 2n² = 32 in [Theorem 2.11, pp. 10–12](https://arxiv.org/pdf/2504.16393v1#page=10). Exchanging X and Y preserves the output and gives 15 advances. Being under the limit on advances alone leaves other comparison costs open.

With Lean 4.37.1 run `lean -DwarningAsError=true references/Sumset.lean`. The [core-only translation](references/Sumset.lean) uses zero-based positions and the first input order. `Sumset.trace` and `Sumset.result` require no axioms. This fixed case refutes the explicit limit. The asymptotic claim, other algorithms and general correspondence to the Python code require separate arguments.
