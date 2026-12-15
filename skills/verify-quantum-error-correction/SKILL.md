---
name: verify-quantum-error-correction
description: Check whether a quantum code, syndrome circuit and decoder correct the claimed error set. Derive a finite logical noise channel and audit fault-tolerance threshold assumptions.
---

# What survives encoding, noise and recovery?

Freeze the code projector P, logical basis, stabilizers or gauge subsystem, ancillas, fault locations, extraction order, decoder, feedforward and success event. Include idle faults, faulty measurement, leakage, correlations, retries and the cost of discarded shots. Distinguish an ideal recovery from the implemented circuit.

1. **Find an indistinguishable pair.** For exact subspace correction of an error span, check P Eᵢ†Eⱼ P = αᵢⱼ P for every pair. This tests whether a recovery exists. In a stabilizer code, two Pauli errors with equal syndrome may differ by a harmless stabilizer or by a logical operation. Exhibit their product on logical states. For a subsystem code specify which gauge actions are immaterial.
2. **Follow the actual faults.** Propagate through the full extraction schedule, retaining the syndrome history available when a correction is chosen. Compute the residual logical operation after decoding. Weight histories with the joint law. Add indistinguishable amplitudes before squaring for coherent errors. Bound omitted probability or amplitude, and report rejection and leakage separately. Check preservation of entanglement with a reference using the [logical channel](../verify-quantum-channels/SKILL.md).
3. **Test the extrapolation.** Pin code family, distance, number of rounds, gate set, classical latency and noise class. A threshold proof needs uniform suppression with increasing resources and a composition argument for the intended computation. Test a correlated process with identical single-site marginals. Use [open dynamics](../analyze-open-quantum-dynamics/SKILL.md) for temporal correlations and [model simulations](../verify-model-simulations/SKILL.md) for full resource accounting.

Return the exact correctable span or failure pair, simulated fault coverage, logical channel, assumptions and scaling gap in the [physics workflow](../engineering-mode/references/physics.md). Reopen if syndrome access, decoder timing or noise support changes.

## A collision in the repetition code

Run `python3 -IB scripts/example.py` here with Python 3.10 or later. The [example](scripts/example.py) encodes into |000⟩ and |111⟩, measures adjacent Z parities perfectly and applies the minimum-weight X correction. Among X masks, zero and the three single flips are correctable. Masks 3 and 4 have the same syndrome and differ by mask 7, logical X. No recovery corrects both on an arbitrary encoded qubit.

For independent flips with probability 1/10, at least two flips occur with probability 7/250. A simultaneous triple flip with probability 1/10 gives identical marginals and logical failure 1/10. In both cases the reported weights specify a mixture of logical identity and X. This calculation excludes phase noise and faulty extraction.
