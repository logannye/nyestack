---
name: protect-data-flow
description: Check who can learn a sensitive value through responses, diagnostics, caches, exports or agent context. Use for confidentiality, redaction and deliberate release of selected information. Use enforce-authority for permission to act.
---

# Check the recipient's view

Pick a private input and one observer who should learn nothing about it. Define which public inputs can affect that observer's view. For intended disclosures, name the recipient, exact projection, purpose and applicable policy. Revisit that permission with `enforce-authority` if necessary.

1. Trace the value through transformations to each recipient. Include errors, telemetry, traces, shared caches, generated artifacts, model context and later readers where applicable. Consider indirect observations such as counts, lengths, ordering and presence. Use `map-guarantees` to inventory writers and `compose-guarantees` when several allowed outputs together could disclose a protected fact.
2. Prefer constructing an allowed projection at a narrow boundary. Remove unnecessary propagation, partition retained state by the relevant authority and limit what tools can read. A clean response can still accompany a revealing trace.
3. Use synthetic inputs in isolated fixtures. Change only the private value. Keep public state, clock, scheduling and other inputs fixed where possible. Check the complete view at each destination against independent expectations. Confirm a designated authorized view changes in precisely the intended way. Separately vary a public input to verify the public observer is working. If a channel is missing or nondeterminism obscures the comparison, leave the claim open.
4. When proposing or checking a fix, give both retests explicitly. The private-only change must leave the protected view unchanged. The public-only change must still produce the expected visible difference. A blank response could otherwise appear to fix the leak.

## Replay a private field change

Install this skill, `engineering-mode` and `compose-guarantees` side by side from the same release. Run the [paired observations](scripts/check.py) with Python 3.10+.

```sh
python3 -IB "$HOME/.agents/skills/engineering-mode/scripts/try_specialists.py" protect-data-flow
```

The protected policy pins two public `contexts` and two synthetic private `variants` in baseline, alternate order. Facts contain exactly three runs.

| Run | Context | Variant |
|---|---|---|
| `base` | baseline | baseline |
| `private_change` | baseline | alternate |
| `public_change` | alternate | baseline |

Each run records `context`, `variant` and `channels` keyed by recipient and destination. Use lowercase SHA-256 digests of independently captured, consistently encoded synthetic values. Hash each complete observation including event boundaries and count. Distinguish a verified empty stream from an unavailable capture. Keep real secrets and their hashes out of these fixtures.

Use 1 to 64 channel labels per group matching `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`. The policy's `public` map pins one expected digest per channel per context. Its disjoint `released` map pins one expected digest per channel per run in table order. Require a visible public control and a visible authorized private change. A constant channel is permitted alongside an active control. The example rejects a trace that changes with the private input despite a correct reply.

Report the checked recipients, inputs, authorized projections, observation method and uncovered channels. Three runs demonstrate only these observations. Timing, other input pairs, other recipients and interactions beyond the recorded views require separate evidence.
