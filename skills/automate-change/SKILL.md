---
name: automate-change
description: Use when a mechanical edit or derivation recurs across many targets and can be reproduced from an authoritative rule. Validate the repeated transformation independently, including exceptions, restart and rerun behavior.
---

# Automate a repeatable change

Complete one representative case manually or inspect a trusted prior example. Identify its inputs, intended result, conditions for skipping it, and the observable check. Select a second, nearby case that must remain unchanged.

When independent changes repeatedly reproduce the same policy in several consumers, consider giving the policy one maintained definition and generating the derived changes. Compare the setup and maintenance cost against the expected number of uses. Validate a consumer independently of the generator and exercise a genuine exception before making its output authoritative. For a small or irregular workload the current supervised path may remain cheaper.

Reuse an existing project tool when it can perform the transformation correctly. Otherwise build the smallest tool that accepts an explicit scope and produces the desired outcome. For state-changing work, expose the exact target set and proposed changes in a preview. Use stable identifiers, verify current preconditions before each write, and record items that have changed since preview. Work within the user's authorized target set.

On disposable inputs, compare the automated result with the manual example. Run the tool twice and inspect whether the second pass produces additional changes. Interrupt the operation partway and resume it. Compare the external outcome with an uninterrupted run, including preserved data, skipped items, and effects outside the files themselves.

For example, a field rename across 30 fixtures should preview all 30 paths and leave a similarly named comment alone. Stop after 12 fixtures, restart, and compare the final tree with a fresh uninterrupted conversion. Report the command, target count, skips, failures, and second-run result. Keep the tool in the project when future repetition or review justifies maintaining it.
