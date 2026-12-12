---
name: qualify-release
description: Use when deciding whether checks apply to the release artifact and deployment configuration. Bind each supported claim to its build, migration state and target. Use gate-integration for the preceding combined-source check.
---

# Qualify a release

Start with the claims the builder intends to make about the release and the acceptance criteria for the target environment. Use the final package, binary, or image as the unit of review. A movable tag or branch name cannot identify its contents.

1. Record the candidate digest, platform, source revision, build recipe, toolchain, dependency locks and feature flags. Link the build record and verify its signature and issuing identity when the project relies on signed provenance. Recover the effective runtime configuration, schema or migration state and relevant external dependency guarantees. Keep secrets out of the record.
2. For each claim, recover the property, assumptions, evidence type, tool version, checked revision and inputs. Trace the checked component into the packaged artifact. Identify any unverified compiler, generator, packaging step or runtime on that path. Say what supports each link, whether a checked translation, reproducible build, test on the packaged artifact, or explicit trust assumption. Signed provenance establishes origin within its trust assumptions. It supplies no proof of behavior.
3. Compare those inputs with the candidate and target. Rerun affected checks or exercise the **packaged** candidate in an authorized representative environment. Keep test results, bounded checks and proofs distinct. Where a check cannot run, preserve the gap and its impact.
4. Return a decision against the agreed criteria with one row per claim. Include the digest, target, evidence link, remaining assumptions, discrepancies and disposition. Separate candidate qualification, authorization to deploy, and observations after deployment. Perform promotion only when authorized. At rollout, use `evaluate-canary` on the exposed cohort and `monitor-assumptions` for premises that depend on the live environment. Missing or stale signals leave the rollout claim unknown. A healthy pre-release check cannot supply a post-release observation.

For example, CI proves an overflow bound with checked arithmetic enabled. The release image came from the same commit with that flag disabled. Withhold the claim for that digest until evidence covers the shipped arithmetic, even if the image signature verifies and smoke tests pass.

Inventory direct, transitive, vendored and generated inputs against the lock and build recipe. Require an authorized builder, independently verified provenance and artifact bytes, and a disposition for each applicable advisory. A new dependency or builder reopens review. Use [separate proof, implementation and provenance observations](../compose-guarantees/references/systems.md) when the release depends on a mathematical result.
