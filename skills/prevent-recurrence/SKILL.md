---
name: prevent-recurrence
description: Use when documented review corrections, reversions, or incidents recur with the same cause. Turn the pattern into a narrow safeguard, replay the mistake and preserve a legitimate neighboring case.
---

# Prevent a recurring failure

Find real prior changes that exhibit the pattern. Identify the common invariant that callers need and where a contributor can currently violate it. Separate unrelated incidents that happen to share an error message.

Prefer a change to ownership, interface, or types when it naturally removes the invalid path. Otherwise use the smallest reliable behavioral test, lint, or validation gate at the point that has the necessary information. Keep judgment-dependent policy in documentation when reliable enforcement is unavailable.

## Test both sides of the safeguard

1. Replay a representative historical mistake against the proposed check. Capture the exact input, build or revision, diagnostic, and observed outcome. Use a scratch copy for deliberate regressions.
2. Replay the nearest legitimate case that resembles the mistake. If a check bans direct cross-module writes, also exercise the authorized migration through the supported API.
3. For a broad new gate, try it against a representative set of existing changes. Report how many were examined, which valid changes it rejected, and where coverage is unknown. Narrow the check or introduce it in advisory mode if its false positives would block ordinary work.
4. Make the diagnostic name the violated invariant and the supported next action. Place the check in the existing development or CI path when doing so is in scope.

If an obsolete path keeps reintroducing the failure, consider retiring it. Identify remaining callers, background jobs, stored data, supported versions and rollback dependencies. Migrate or preserve legitimate uses, verify the supported path under the original workload and confirm obsolete traffic has ceased over an informative window. Remove the path only within the requested change scope. Record the observed user impact, mitigation, recovery evidence and remaining risk. When reporter follow-up is authorized, use the agreed recipient and channel. Otherwise prepare the update for its owner without sending it.

Return the history that justifies the safeguard, the point of enforcement, the failing and allowed examples, and the validation command. Record any remaining exceptions and their ownership so future agents can apply the same reasoning.
