---
name: evaluate-canary
description: Use when deciding whether to expand, hold or recover an already exposed canary. Compare candidate and control cohorts, identify missing outcomes and check a compatible recovery route within existing authority.
---

# Decide whether to expand a canary

Identify the candidate and control artifact digests, configuration, exposed population and rollout authority. Use the project's rollout tool. Evaluation alone authorizes no traffic change. Before looking at results, record the important cohorts and journeys, acceptable difference from the control, absolute service objectives, minimum exposure and observation time, critical stop conditions and recovery route. Define exposure in eligible users or operations for each arm. Repeated retries from one user may provide little independent evidence.

Compare contemporaneous cohorts with similar workload, geography, data versions and dependency health. Check assignment, event delivery and the lag between an attempt and its final outcome. A common dependency can depress both arms. A small affected cohort can disappear in the aggregate. Report raw denominators and uncertainty for each required cohort, with dropped reports and unobserved outcomes visible. If the evidence cannot resolve the prespecified threshold, hold at the authorized level unless the stop policy calls for a safer action.

| Decision | Evidence and response |
|---|---|
| Advance | Exposure and observation windows are complete, required cohorts meet absolute and relative limits, evidence is attributable, and recovery is available for the state the candidate actually wrote. Recommend only the next authorized increment. |
| Hold | Coverage, comparability, attribution or recovery evidence is incomplete. Give the missing observation, a time or condition to revisit, and what to do if safe observation cannot continue. |
| Recover | A defined critical condition or user-impact limit is breached. Stop expansion, identify the affected users and data, and recommend the tested recovery action within its authorized scope. Preserve evidence. |

Before recommending rollback, check whether the previous reader, writer and background worker can handle data and queued work produced by both versions. If they cannot, name a rehearsed forward fix, compatible route or containment action. Leave untested recovery open and escalate if no safe authorized action is available. A known breach still warrants containment when other signals are missing. After recovery, verify caller-visible outcomes and completion of outstanding work.

Hand back the decision, artifact and exposure, measurements by cohort, remaining uncertainty and the next check. Distinguish recommendation, action taken and observed recovery.
