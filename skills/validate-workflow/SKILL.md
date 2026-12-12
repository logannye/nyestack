---
name: validate-workflow
description: Evaluate whether a first-time customer or integrator can complete a core task and recover from a realistic interruption. Use for onboarding, prototypes, SDK journeys, or checking whether a release improved an agreed user outcome.
---

# Validate the first successful workflow

Name the intended user, what they arrive with, and the first outcome they would recognize as useful. Define the end condition in the user's terms. A developer integrating an SDK might need to retrieve an object from a separate process after writing it. A successful build alone does not settle that question.

For a costly interaction choice, find one task that separates the current design from a challenger. Agree what would justify switching. If cheap, put both prototypes behind a temporary switch. Reset the same scene, inputs and permissions before each attempt. Repeat the same viewport change and interruption. Compare assistance, immediate feedback, focus, recovery and the durable result after reopening. Keep the current design on a tie. Use fresh participants for first-use claims and separate observations about a prototype from evidence of customer demand.

## Observe the attempt

- Prepare a realistic starting point with the intended documentation, permissions, and sample data. Use a prototype if it is sufficient to settle the product decision. Label any simulated steps and avoid inferring behavior of the missing implementation.
- Give the participant the goal without prescribing the clicks or commands. Record the first pause, wrong turn, unexpected message, or request for help. If a hint is needed, mark where independent completion ended and whether the hint led to recovery.
- Use one realistic interruption, such as an expired sandbox credential. Observe whether the public interface explains the next step and whether the user can resume without losing previous work.
- When a change is in scope, improve the specific step where the user struggled. Rerun from a comparable starting point. Use `design-user-experience` for the design of that step. A fresh participant gives stronger first-use evidence than someone who has learned the workaround.

An agent walkthrough is useful when participants are unavailable. Identify it as a proxy and preserve the open question about human usability. Report the starting conditions, observed outcome, assistance given, recovery result, and the smallest product decision these observations support.

## Check what happened after release

When the question is whether shipping helped, recover the proposed user outcome, eligible cohort, baseline or comparison, observation window and decision threshold. Verify which release the cohort received. Use authorized outcome data and account for eligible users, exposure, adoption, attempts, successful completions, errors and incomplete observation. Keep user and attempt denominators distinct. A missing event may leave completion unknown. Compare like populations and check whether instrumentation or traffic changed. An uncontrolled trend alone cannot establish the release caused it.

Report the observed change and uncertainty separately from deployment health. If the hypothesis failed, return the finding and its cost to whoever allocates work, with a discriminating follow-up or a reason to stop. If observation is immature or unavailable, give the missing evidence and avoid calling the hypothesis settled.
