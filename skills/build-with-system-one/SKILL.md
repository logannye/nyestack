---
name: build-with-system-one
description: Start here for every System One model build, integration, change, review or evaluation, including TypeSafe AI's Jev, framework wrappers and future architectures that produce features, rankings, vectors or streams.
---

# Build software around a System One model

Use this guide first for the System One portion of a task, including work discovered inside an adapter. Confirm the model from the request or the actual execution path. Trace an imported wrapper or workflow node to its provider and consumer. A generic score, a fast model, an unused dependency or a name in copy alone does not establish use.

## Start with one consumer

Trace one input to its observable result. Write down what the software must preserve even if the model returns an arbitrary well-formed value. Define useful success, ambiguity, missing evidence, unsupported capabilities and service failure. Identify who owns each fact, gate and effect. Keep precise calculations, access checks and writes in code. Use the model for the narrow interpretation or learned representation that materially changes the result. [TypeSafe architecture](https://docs.typesafe.ai/concepts/how-to-build-with-system-one)

Record the actual model and adapter revisions, input boundary, output type, units, uncertainty semantics, state ownership, reset behavior, batching guarantees and validity window as applicable. Check these against a real caller and the pinned interface. Keep unsupported capabilities explicit. A vector does not acquire a probability interpretation because a consumer wants a cutoff.

## Require every applicable procedure

Apply `verify-contracts` with this entry guide. Open each applicable guide in full before its decision, even for a small change. Use the trusted engineering-mode router's `open NAME` when necessary. In the work record, link each deciding fact to its guide, owner, decision and evidence. Carry the full required set through delegation and recheck after discovering new evidence or consumers. Keep other applicable project and engineering checks.

| When the work touches | Confirmed fact | Guide | Required result |
|---|---|---|---|
| Inputs, retrieval, memory, images or candidates | `system-one-evidence` | `prepare-system-one-evidence` | Reproducible input and coverage check against independent sources |
| Predicates, alternatives, rubrics or localization questions | `system-one-questions` | `design-system-one-questions` | Versioned question and examples that distinguish neighboring cases |
| Jev transport, model selection or wrapper | `jev-integration` | `integrate-jev-api` | Effective request and validated, correctly bound response or explicit failure |
| Control flow, downstream models, ranking, state or effects | `system-one-workflow` | `compose-system-one-workflows` | Dependencies, deterministic composition and replay at the consumer |
| Meaning, validity or quality of a reading | `system-one-signals` | `validate-system-one-signals` | Independent check in the output's own units and scope |
| Actions, thresholds, review or adoption | `system-one-decisions` | `evaluate-system-one-decisions` | End-to-end outcomes, unresolved cases, workload and verdict |

For a new Jev support router, use all six specialists. Ask about risk even when department selection seems clear. Replay a missing risk result and require the documented fallback. For a System One encoder feeding search, check evidence, composition and signal validity. Test mismatched encoder and index revisions even at identical dimensions. Add action evaluation when its results drive a policy. Skip Jev transport and question design for a provider without those interfaces.

In a mixed task, add confirmed facts to the existing plan. Use `system-one` for the common requirements, `system-one-build` for a full provider-independent build and `jev-build` for a full Jev build. Add `system-one-protocol` for interleavings. These examples show a full Jev build and a narrower evidence change in a trusted global installation.

```sh
router="$HOME/.agents/skills/engineering-mode/scripts/route.py"
python3 -IB "$router" plan --fact jev-build --fact system-one-protocol
python3 -IB "$router" plan --fact system-one --fact system-one-evidence
```

Use the scope of the actual decision. Applying a fixed rule to supplied records can exercise the entire model pipeline without changing a shared guarantee. Add `compose-guarantees` when components make interdependent promises, and `reconcile-data` when source or delivery coverage needs an independent check. A shared input or a revision number alone establishes neither obligation. Keep every mandatory project check.

## Turn the design into a checked implementation

1. Give each caller promise a stable ID, accepted inputs, explicit assumptions, permitted effects and executable postconditions. Record all writers, including fallback and recovery paths. Use `compose-guarantees` when components share the promise. Check that the constraints permit a useful result.
2. Follow the [contract workflow](references/contracts.md) and run the project's checks on its actual implementation. Formalize critical invariants with a machine-checked theorem and link its definitions to the shipped code. For interleavings use `verify-protocol`, model actual commit and acknowledgment boundaries, then replay a contested schedule through the adapter. The [proof examples](references/proofs.md) show a Lean policy theorem and a TLA+ delivery model.
3. Exercise the public consumer with an independent oracle, a reachable success and a deliberately broken case. Confirm that the verifier rejects the defect. Keep formal proofs, bounded exploration, implementation tests and empirical model quality separate. A policy proof cannot establish that a reading is true.
4. Bind evidence to the checked revision, configuration, tools and assumptions. On a changed premise use `maintain-proofs` and recheck affected consumers. Enroll the checks in the project's verification gate where available. Keep missing, failed or stale evidence open. Never infer permission to transmit data or deploy from skill selection.

Run the checker on a trusted project contract and independently captured observations. The bundled pairs illustrate the format.

```sh
skill="$HOME/.agents/skills/build-with-system-one"
python3 -IB "$skill/scripts/check_contract.py" "$skill/examples/triage.json" "$skill/examples/triage-observations.json"
python3 -IB "$skill/scripts/check_contract.py" "$skill/examples/encoder.json" "$skill/examples/encoder-observations.json"
```

These examples only check the supplied records. Require separate proof and implementation evidence through the project's verification gate. Deliver the trace, applicable procedures and their concrete artifacts, checked claims with rerun commands, limits and outstanding obligations. For design-only work mark unperformed checks as planned.
