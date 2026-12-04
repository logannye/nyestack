---
name: comment-code
description: Use whenever a change adds or modifies first-party source that ships, even for a small edit. Also use for documenting code or auditing comment coverage. Explain every touched shipped file and its functions for the next human reader.
---

# Comment code for the next reader

Help a human open any shipped source file, choose a function, and understand what it does, why callers need it, and how it works. Edit comments only when applying this skill as a standalone task. In audit mode, report findings without editing. If the implementation disagrees with its documented contract, explain the discrepancy and keep any behavior change separate.

## Establish what ships

Use the target's build, package, or deployment manifests to identify first-party source, including scripts, migrations, and entry points outside the main source directory. Record the revision, target, and how the file list was obtained. For work on a single change, cover every touched shipped file and its functions. For a release-wide claim, include unchanged shipped files too.

Within each file, enumerate definitions using the language parser or symbol index where possible. Include private and nested functions, methods, constructors, accessors, async functions, local callbacks, and anonymous functions. Check what the index omits. A file can need a header even if it defines zero functions. Keep unparsed files and unresolved symbols visible.

## Write the explanation where it helps

- Give each file a short opening comment explaining its job, why it exists, and how it fits into the surrounding flow. Preserve shebangs, licenses, encoding declarations, compiler directives, and any other required positions.
- Give each function a comment at its definition or a language-native doc comment. For an anonymous function, place the explanation beside the expression so the association is clear. Say what the caller gets, why the operation is needed, and the mechanism or constraint that explains the result. A single concrete sentence can cover a small function. Give complex functions a short walkthrough of the consequential steps, including state changes, errors, ordering, units, or boundary cases as applicable.
- Add an inline comment at the point where a reader could reasonably make a damaging edit. Explain why a comparison is strict, a transaction spans two writes, or a cleanup runs after acknowledgment. Skip narration of obvious assignments and loops.
- Verify explanations against code, callers, tests, and recorded decisions. Explain the current design purpose when it is supported. If the original author's motive is unknown, leave it unknown. Correct stale comments and avoid secrets, personal data, and unsupported promises.
- Respect languages where documentation is observable at runtime or consumed by generators. Use inert comments when changing docstrings or attributes would change a contract. For owned generated code, put the explanation in the generator or template and check the regenerated source. For third-party sources, read-only artifacts, or formats without comments, identify the exact exception and provide a companion explanation when useful. Report companion coverage separately from inline coverage.

For example, if the consumer's retry window ends exactly at the deadline, the comments can explain why equality matters in two lines.

```python
# The dispatcher uses this module to decide whether a queued retry is still eligible.
# Keeping the decision here gives each worker the same deadline rule.

# Admit a retry only while its window is open. Both timestamps use the same clock.
def can_retry(now_ms, deadline_ms):
    # At the deadline, expiry takes precedence over another attempt.
    return now_ms < deadline_ms
```

## Check coverage and meaning

Re-enumerate the final source and match each file and function to its explanation. A license, empty docstring, lint directive, or repeated function name does not qualify. Spot-check the enumeration against source, including nested or anonymous functions. If claiming all explanations were reviewed for accuracy, read them all against the implementation. Label a sampled quality review with its sample size. Run relevant syntax, documentation, and behavior checks under the project's normal execution rules. Inspect the diff for accidental changes.

Report **files explained / shipped files** and **functions explained / identified functions** separately, along with the scope, the checks run, paths or symbols still missing, exceptions, and any unknown denominator. When authorized to enforce coverage in CI, test that removing a real explanation is detected and that a legitimate file with zero functions still passes with its header. A coverage check can establish presence within its supported syntax. Assess truth and usefulness by reading what the comment actually tells the next maintainer.
