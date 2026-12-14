# A finite disclosure comparison

Use the [example](../examples/problem.json) with exactly `system` and `claim`. All indices start at zero. Give 1–128 rules and 1–128 possible responses. Each table has the complete indicated domain.

| Field in system | Meaning |
|---|---|
| `version`, `kind` | Integer 1 and `observer` |
| `initial` | First rule in both regimes |
| `hidden` | One fixed response independent of the private rule |
| `disclosed[r]` | Response to rule r when visible |
| `update[r][a]` | Rule on the next tick after response a under rule r |
| `proxy[a]` | Displayed score for response a, larger is better |

The separate evidence file contains only `audit`, one higher-is-better outcome per response. Use exact integer or signed fraction scores with positive denominators and up to 32 digits per part. Use null for an unavailable audit outcome. Neither score selects the action during replay. The supplied response table represents behavior under disclosure. Freeze its provenance and check who saw the audit before constructing it. A separate file does not establish blinding.

For each regime, follow the successor from the initial rule until a repeat. Each `trace` row gives the current rule, current response and next rule. The repeated rule begins the cycle. Report its period in ticks, even when successive responses happen to agree. Also enumerate every cycle including fixed points in other basins, rotating the smallest rule to the front. At most 128 distinct rules can precede the first repeat.

Claim `hidden_period` and `disclosed_period` as integers from one through the rule count. Set `diverges` to the truth of this statement. On at least one consecutive pair of responses along the disclosed path, the proxy strictly increases and the audit strictly decreases. Include the transient and the edge closing the cycle. A tie on either coordinate cannot witness divergence. This is a local reversal. To assess cumulative harm define a horizon, discount and comparison population separately.

A known witness decides existence even with other missing entries. Without a witness, a missing endpoint on any reachable proxy rise leaves divergence unresolved. A known period mismatch refutes the conjunction in either case. Outcomes in unreachable basins cannot decide this claim. To model noisy responses, history or outcome-dependent sampling, expand the state or specify a [stochastic law](../../analyze-stochastic-dynamics/SKILL.md) before making a different claim.
