---
name: diagnose-defect
description: Use when a specific observed failure needs a reproducible explanation or repair. Distinguish plausible causes and find the first broken invariant. Use partition-failures when several investigators need separable reproductions.
---

# Diagnose a defect

Write down what the affected caller did, what the contract promises, and what was observed. Preserve the smallest faithful input, revision, and environmental conditions. For intermittent faults, retain timestamps, ordering, and relevant state rather than repeatedly changing code until the symptom disappears.

Trace the failing observation backward to the first incorrect decision or missing effect. Ask whether the state that triggered it is legal. A legal pending state may need a different response from a forbidden state that was incorrectly created upstream.

When several explanations fit, state the alternatives and predict the observation that would distinguish them. Take the least disruptive decisive measurement. For example, an acknowledged record missing from a query could be a lost write or a stale reader. Read the authoritative store at the relevant revision or transaction boundary, then trace the reader if the write is present. Record timing when eventual visibility is part of the contract.

During a live incident, assign one accountable owner to coordinate authorized mitigations. Parallel workers can independently inspect read-only evidence from implicated changes, resource saturation and affected cohorts. Record which mitigation changed what and when so competing interventions do not obscure the result. After mitigation, repeat the affected user's operation and inspect completion, errors and backlog for the affected cohort over the service's agreed observation window. If the process is healthy but callers still fail, or telemetry is missing, report recovery as incomplete or unknown. Preserve evidence for causal investigation even when mitigation precedes diagnosis.

If a repair is requested, change the owner of the violated invariant, replay the original failure, and exercise a nearby valid case. For the record example, a legitimately pending write should remain observable as pending. Look for sibling paths that share the same faulty decision before generalizing the fix.

Report the reproduction, first known divergence, evidence distinguishing the cause, and repair checks if performed. Keep the diagnosis conditional when observations admit competing causes. For diagnosis-only work, hand back the evidence and proposed repair.
