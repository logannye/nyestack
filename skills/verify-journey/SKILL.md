---
name: verify-journey
description: Exercise a real user journey through a product's public interface, or build a project-specific driver for doing so. Use when a feature, release, or integration needs observable end-to-end evidence.
---

# Verify a product journey

Identify the actor, starting conditions, action, and result the actor should see. Read the shipped interface, existing test driver, and documented startup command. Choose the entry point that the intended user actually uses. Reuse the project's harness where it can drive that path.

1. Record the tested revision or build, environment, and any substituted external dependency. Start from known, isolated state. Check that the instance is ready to perform the action.
2. Drive the action and capture its receipt, identifier, exit status, or visible result. For asynchronous work, wait for the documented completion condition with a deadline. Acknowledgment establishes receipt.
3. For a consequential write, read the result through an independent supported interface and compare it with an expectation derived from the input. Exercise a meaningful failure or recovery path where it affects the promise.
4. Keep the command and necessary evidence outside disposable state. Clean up resources created by this run. When asked for a reusable driver, run the documented command from a fresh starting state before handoff.

Report each relevant journey as passed, failed, blocked, or unexercised. Attach observed results to the revision they describe. Give a failed journey's smallest useful reproduction and a blocked journey's missing prerequisite.

For an import of three uniquely identified records, wait until the job finishes, then retrieve the three identifiers and compare the values. A success receipt followed by two stored records is a failed journey.

When the promise must survive many possible action sequences, reuse the verified driver with `test-stateful-features` to explore and replay them.
