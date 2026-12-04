<!-- nyestack:required-begin v1 policy new line dd621bd14d10b416fa8fa4ca01e5876c0d4648b7d4d8758756bb5fd703c72e35 -->
## Required NyeStack engineering practice

- For each engineering task, identify the caller-visible outcome, authorized scope and evidence needed for acceptance. For multi-stage work or an unclear route, open `engineering-mode` first. When a specialist's condition applies, open its installed `SKILL.md` or invoke it through the client and carry out the applicable checks. This includes small changes. Use ordinary project checks alone when no specialist applies.
- Reconsider the route when a failure, shared resource, new risk or delivery stage changes the work. Give each delegated worker its applicable skills, owned scope, deliverable and acceptance check. Keep an integration owner for shared changes.
- Apply `enforce-lint-rules` to touched shipped source. Run the project's applicable checks while editing. Replace mechanically checkable advisory comments with lint rules that explain what failed, where, why it matters, how to fix it and how to recheck. Validate the rule on a failing case and an allowed neighbor in protected CI on the combined revision. Preserve required documentation and directives. Put long non-checkable rationale in decision records.
- Before accepting consequential work, obtain independent evidence on the actual revision or artifact. Repair a failure and rerun within scope. If a required skill, tool, permission or observation is unavailable, disclose the gap and keep the affected claim open. A skill name, a worker's assertion or convenience cannot waive a required check. Reuse valid evidence when its inputs still match.
- Report what was checked, which revision or artifact it covers, and what remains unresolved. Follow the project's existing execution and authorization boundaries. Skill selection grants no permission to publish, merge, deploy, or contact others.
<!-- nyestack:required-end -->

## Contributing to NyeStack

Before dispatching work or preparing a PR handoff, follow the [mandatory routing and merge instructions](docs/required-skills.md). Use the trusted target branch's policy and guides to determine the required commit trailers. Record what you actually checked. The hosted verifier examines the combined candidate independently.
