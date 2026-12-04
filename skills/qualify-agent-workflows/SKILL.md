---
name: qualify-agent-workflows
description: Decide whether a recurring class of engineering tasks can be delegated with less supervision. Use when qualifying an agent workflow, comparing it with a deterministic tool, or rechecking it after the model, tools, permissions, or task population changes.
---

# Qualify a workflow for bounded delegation

Start with recurring work someone actually supervises. Name the consumer, the result they need, the eligible task population, explicit exclusions, and the supervision being considered for removal. Unknown product intent remains a question for its owner. If a deterministic command can do the complete job, compare that simpler option with the current supervised process.

1. **Freeze the trial.** Record the workflow revision, model, tools, execution environment, permissions, time and cost limits, and when the worker must stop or escalate. Separate the ability to recommend a change from authority to perform it. Inspect the tool or CI controls that enforce consequential restrictions. A sentence in a prompt does not restrict a credential.
2. **Build an independent grader.** Derive observable outcomes from the consumer’s contract. Give the agent public examples and fast feedback. Keep the final grader, held-out cases and authoritative inputs outside its writable scope. Check the final state through the consumer interface. Include expected refusals, unavailable evidence and a valid alternative implementation. Make sure a plausible incorrect result fails for the intended reason.
3. **Run against the incumbent.** Freeze the acceptance and stop criteria before observing results. Cover representative tasks, difficult cases and boundaries. Reset state between attempts. Repeat variable tasks within a declared budget. Record each eligible case and attempt, including abandonment, timeout, infrastructure failure, correct escalation and unauthorized effect. Count retried work once when reporting accepted outcomes, and charge all attempts to time and cost. Keep unobserved outcomes open.
4. **Choose a delegation scope.** Compare independently accepted work, wrong accepts, unnecessary and missed escalations, operator minutes, total elapsed time, cost and downstream repair. Separate a useful repair discovered by the grader from a success on first submission. A missed critical control disqualifies the affected scope. Sparse, contaminated or unrepresentative evidence supports continued supervision. Where warranted recommend bounded delegation or deterministic automation, with the owner, evidence, limits and trigger for requalification. A recommendation never grants additional privileges.

For example, a distribution workflow can report success while one client's native catalog is missing a skill. Exercise both real consumers. A different directory layout that satisfies the consumer contract should pass unless layout itself was promised. With publishing authority removed, the worker can still do the permitted local checks and report that publication did not occur.

Return the versioned task definition and decision, independently replayable evidence, all case and attempt denominators, remaining exceptions, and which model, policy, grader, tool or workload changes would invalidate the recommendation. A passing example qualifies only that example until the broader task family has evidence.

For repeated trials, the [trial accounting guide](references/trial-accounting.md) includes an optional offline summary command that preserves unattempted cases, costs and earlier wrong accepts.
