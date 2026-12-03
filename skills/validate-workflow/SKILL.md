---
name: validate-workflow
description: Evaluate whether a first-time customer or integrator can complete a core task and recover from a realistic interruption. Use for onboarding, product prototypes, SDK journeys, and usability decisions.
---

# Validate the first successful workflow

Name the intended user, what they arrive with, and the first outcome they would recognize as useful. Define the end condition in the user's terms. A developer integrating an SDK might need to retrieve an object from a separate process after writing it. A successful build alone does not settle that question.

## Observe the attempt

- Prepare a realistic starting point with the intended documentation, permissions, and sample data. Use a prototype if it is sufficient to settle the product decision. Label any simulated steps and avoid inferring behavior of the missing implementation.
- Give the participant the goal without prescribing the clicks or commands. Record the first pause, wrong turn, unexpected message, or request for help. If a hint is needed, mark where independent completion ended and whether the hint led to recovery.
- Use one realistic interruption, such as an expired sandbox credential. Observe whether the public interface explains the next step and whether the user can resume without losing previous work.
- When a change is in scope, improve the specific step where the user struggled. Rerun from a comparable starting point. A fresh participant gives stronger first-use evidence than someone who has learned the workaround.

An agent walkthrough is useful when participants are unavailable. Identify it as a proxy and preserve the open question about human usability. Report the starting conditions, observed outcome, assistance given, recovery result, and the smallest product decision these observations support.
