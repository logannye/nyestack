---
name: comment-code
description: Deprecated compatibility entry for requests that explicitly name comment-code. Open enforce-lint-rules for current source guidance, actionable checks and the treatment of redundant comments.
---

# Migrate an existing comment-code request

Open the installed [enforce-lint-rules](../enforce-lint-rules/SKILL.md) guide and follow it. An older task or integration may still use this name. For new assignments and policy entries use `enforce-lint-rules`.

Convert mechanically checkable advice into a precise rule with a repair the next worker can apply. Run the relevant check in the edit loop and on the combined revision. Keep required documentation and move long, non-checkable rationale to a decision record. A request for an explanation or public API documentation still deserves that deliverable. For a confusing code path use `review-readability`. An old guide name creates no file- or function-level comment quota.

If a consuming repository explicitly enforces its own legacy policy, report that fact and migrate its checks with the policy owner's authorization.
