---
name: verify-developer-docs
description: Check developer tutorials, quickstarts, and recovery guides against their documented release and environment. Use when onboarding instructions, API examples, or troubleshooting steps make executable claims.
---

# Verify developer documentation

Identify the intended reader, the version they can install, their starting environment, and the observable task they should finish. For upcoming releases, label the exact build under test. Keep tutorial steps, reference facts, and architectural explanation suited to their distinct purposes.

Follow the published instructions in order using a disposable environment with only the stated prerequisites. Install from the documented distribution and verify the actual version. Avoid inheriting local credentials, unpublished packages, cached configuration, or shell aliases that would hide missing setup. Use an authorized sandbox or fixture for operations involving external effects.

Capture the first failed step, its error, and the missing prerequisite or incorrect claim. For a recovery guide, create the described starting failure and observe that the recovery restores the promised behavior. A successful process exit may still leave a missing resource or unusable output, so read the result through the documented interface. If access prevents a live check, identify the exact unverified step.

For example, a quickstart may use a flag available only on the development branch. Run the example against the released package, correct the supported invocation or label the upcoming version, and repeat from a clean start. Report the release, environment, command path, observed outcome, and any gaps. For conceptual documentation, review the terminology and references against the version it describes.
