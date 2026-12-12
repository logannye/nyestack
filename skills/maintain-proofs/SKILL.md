---
name: maintain-proofs
description: Reassess whether an existing proof or formal check still applies after code, storage guarantees, configuration, callers, or proof tools change. Use for proof drift and revisions to previously verified contracts.
---

# Maintain proofs

Open the existing contract and evidence record, including any produced by `verify-contracts`. Recover the theorem or property, covered artifact, assumptions, bounds, last checked revision, and rerun command. Keep this record as the place to update the conclusion. When prior evidence is missing, identify the gap and establish a new baseline where feasible.

1. Run the recorded check and state which revision and configuration it actually exercised. Compare the recorded inputs with current code and effective configuration. Trace moved functions, new callers, schema semantics, compiler settings, database guarantees, and changes in the verifier when they can affect the claim.
2. For each affected guarantee, decide whether the original assumptions still hold. For a separate model, identify the concrete operations corresponding to its transitions. Establish anew any correspondence changed by the diff. Track unaffected claims independently.
3. Rerun the affected checks. Replay a counterexample through the implementation where feasible. Distinguish a real defect, a stale model or harness, an intentional contract change supported by requirements, and an obligation that remains open.
4. Update the checked revision only after the relevant evidence supports the new conclusion. Record altered assumptions or bounds and the evidence behind them. Keep unresolved guarantees visible.

For shared promises use `compose-guarantees` to trace every consumer whose assumption changes, including unchanged callers. Recheck the joint obligation with its current prerequisites.

For example, deployment changes transaction isolation while the source of a reservation function stays identical. Its model still assumes one atomic capacity check and decrement. Reopen that guarantee and examine the actual storage behavior under the new setting. A passing model run alone leaves the implementation correspondence open.
