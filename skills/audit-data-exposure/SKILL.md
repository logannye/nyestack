---
name: audit-data-exposure
description: Decide whether evaluation evidence is still independent. Trace leakage across related samples, fitted transforms, retrieval, synthetic data, checkpoints and feedback used by researchers or agents.
---

# Trace what could influence the answer

Start with the claim and the instant at which each decision had to be made. Generalizing to new people, future measurements on known people and unseen questions about a public document each permit different information. State the unit of separation, cutoff, allowed context and intended recipients.

Keep independence and permission separate. A fresh holdout may be off limits to an external judge. An approved dataset may already have influenced selection. Use `review-research-ethics` for study permissions, `protect-data-flow` for what recipients can learn and `enforce-authority` for who can perform an operation. When both independence and permission matter, identify which assignments satisfy each and which satisfy both.

## Follow information across the split

- Trace evaluation units to source identities, revisions, groups and availability times. Look for shared parents through batching, paraphrase, translation, overlapping windows and synthetic generation. Test approximate matches on known relatives and plausible unrelated neighbors. Inspect ambiguous pairs before declaring overlap.
- Follow training and selection through preprocessing fits, feature stores, teacher inputs, checkpoints, retrieval snapshots, prompts, rubrics and judges. Check what actually ran against the intended partitions. A date on a record can precede its availability.
- Reconstruct who received labels, hints, examples, aggregate scores or rankings and which choices followed. Include dashboards, logs, copied artifacts and parallel workers. Distinguish possible access, observed access and demonstrated influence. Missing logs or opaque pretraining can leave independence unresolved.

For each affected claim, give the shortest exposure path, evidence for each link and the remaining blind spots. Preserve confidentiality using authorized identifiers. If exposure was allowed under a planned adaptive procedure, verify its assumptions and remaining budget. Otherwise treat results that informed selection as exploratory. Refit affected stages from the permitted inputs and seek independent confirmation for the revised procedure. A new agent inherits the choices its predecessors made.

## Example of a forecast audit

A team predicts tomorrow's load at noon. Yesterday's demand first appeared at 08:00 and was corrected at 15:00. A historical export keeps only the correction. Both rows would pass a filter on the day of consumption.

Replay with the initial reading and check whether changing the later correction affects the noon features, fitted scaler or selected model. Any such dependence defeats the as-of claim. If the original snapshot is unavailable, report the gap. A successful replay today cannot recover yesterday's undocumented inputs.

Use `reconcile-data` for delivery completeness and `verify-incremental-computation` for cache correctness at the authorized cutoff. Either can succeed on a source containing future information.
