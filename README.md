# NyeStack

Hi, I’m Logan Nye. I built **NyeStack** to make it easier to be the one person steering a team of coding agents. If one agent builds an export API and another adds the Download button, I want someone to click that button, open the file, and check that the rows match what’s on screen.

NyeStack is a collection of 25 skills. Each skill is a short Markdown guide your coding agent can follow in your project. Some help you work through a design before writing code. Others help agents divide up the work, test the pieces together, or bring you a decision that needs your judgment. You can use them with a single agent, too.

**Start with `engineering-mode`.** After installing NyeStack, open Codex in your project and type a request like the one below in the chat. Describe the feature and how you’ll know it works.

```text
$engineering-mode Add CSV export to the dashboard. Download the file
from the page and check that it contains the rows shown by the current filter.
```

`engineering-mode` picks the skills that fit the job. When you already know what you need, you can go straight to a specialist. For example, ask `$verify-journey` to check an export someone has already built.

## Install

Run the following in the **project where you want to use NyeStack**. The skills CLI requires Node.js 22.20 or later and Git. This command installs all 25 skills for Codex in the current project.

```sh
npx --yes skills@1.10.0 add logannye/nyestack --agent codex --skill '*' --yes
```

To install only the skills you need, name them explicitly. For another supported agent, replace `codex` with its identifier, such as `claude-code` or `cursor`.

```sh
npx --yes skills@1.10.0 add logannye/nyestack --agent codex --skill verify-journey verify-contracts --yes
```

Add `--global` to the install command for a personal installation across projects. To preview the skills before installing, run `npx --yes skills@1.10.0 add logannye/nyestack --list`. The files also follow the Agent Skills format, so you can copy an individual directory from `skills/` into a skill directory your agent recognizes. [Skills CLI documentation](https://github.com/vercel-labs/skills) · [Agent Skills specification](https://agentskills.io/specification)

After a project installation, list the discovered skills. To reproduce it elsewhere, commit the generated `skills-lock.json` to your project and restore it with the same CLI.

```sh
npx --yes skills@1.10.0 list --agent codex
npx --yes skills@1.10.0 install --agent codex --frozen-lockfile
```

## Use

Open the target project in your agent. In Codex, select a skill by typing `$` and its name. Include the outcome you want and any boundary that matters, such as “review only” or “stop before deployment.”

```text
$engineering-mode Add CSV import to the admin API. Design the interface,
implement it, and verify a complete import through the public API.

$coordinate-workers Split the export change across the API and UI.
Give one worker ownership of the integrated acceptance run.

$verify-contracts Verify that retrying a completed import with the same key
cannot create another batch. Distinguish proved behavior from test coverage.

$founder-brief Summarize the API and UI workstreams. Identify any decision
they need from me, the options, and which releases those options affect.
```

Each skill is a Markdown instruction file. Your agent supplies the execution tools and uses the target repository’s commands and permissions. A proof needs a stated property, an appropriate verifier, and evidence linking it to the code. A release needs evidence for the integration revision and the release stage you asked about.

## Skill directory

### Design the change

| Skill | Use it to |
|---|---|
| [engineering-mode](skills/engineering-mode/SKILL.md) | Route an engineering request and verify that it reached the requested delivery stage. |
| [design-interface](skills/design-interface/SKILL.md) | Compare interfaces from a caller’s perspective, including ownership and recovery. |
| [model-domain](skills/model-domain/SKILL.md) | Represent valid states and transitions while preserving unusual legal cases. |
| [validate-boundaries](skills/validate-boundaries/SKILL.md) | Give adapters consistent semantics for missing values, units, and versions. |
| [validate-workflow](skills/validate-workflow/SKILL.md) | Observe whether a new user can succeed and recover from a common error. |
| [compare-designs](skills/compare-designs/SKILL.md) | Compare candidates with the incumbent under the same rubric and budget. |

### Build and integrate

| Skill | Use it to |
|---|---|
| [plan-delivery](skills/plan-delivery/SKILL.md) | Break work into independently checkable units and expose dependencies. |
| [coordinate-workers](skills/coordinate-workers/SKILL.md) | Allocate ownership, combine parallel work, and verify the integrated result. |
| [design-retries](skills/design-retries/SKILL.md) | Handle duplicate requests and lost acknowledgments across external effects. |
| [design-concurrency](skills/design-concurrency/SKILL.md) | Protect a genuinely shared invariant under conflicting operations. |
| [assess-impact](skills/assess-impact/SKILL.md) | Trace compatibility across clients, stored data, deployment, and rollback. |
| [migrate-interface](skills/migrate-interface/SKILL.md) | Move consumers safely and establish when the legacy path can be retired. |
| [automate-change](skills/automate-change/SKILL.md) | Turn a mechanical sweep into a previewable, repeatable, resumable operation. |

### Verify and review

| Skill | Use it to |
|---|---|
| [verify-journey](skills/verify-journey/SKILL.md) | Run a real product journey and read back its observable effects. |
| [test-contract](skills/test-contract/SKILL.md) | Check that a behavioral test catches a defect and survives a valid refactor. |
| [verify-contracts](skills/verify-contracts/SKILL.md) | Design or prove a caller-visible guarantee and state what remains assumed. |
| [maintain-proofs](skills/maintain-proofs/SKILL.md) | Determine whether an earlier proof still applies after code or environment changes. |
| [challenge-change](skills/challenge-change/SKILL.md) | Independently reproduce findings and identify consequential unresolved questions. |
| [measure-performance](skills/measure-performance/SKILL.md) | Measure correctly completed work, tail behavior, and meaningful product impact. |
| [review-readability](skills/review-readability/SKILL.md) | Discover where a new maintainer loses track of ownership or mutation. |

### Maintain the product and the team

| Skill | Use it to |
|---|---|
| [diagnose-defect](skills/diagnose-defect/SKILL.md) | Distinguish competing causes and locate the first violated invariant. |
| [prevent-recurrence](skills/prevent-recurrence/SKILL.md) | Turn repeated failures into safeguards that still allow legitimate neighboring behavior. |
| [record-decisions](skills/record-decisions/SKILL.md) | Preserve consequential choices, supporting evidence, and corrections across workers. |
| [verify-developer-docs](skills/verify-developer-docs/SKILL.md) | Run first-use and recovery guides against the documented release. |
| [founder-brief](skills/founder-brief/SKILL.md) | Turn updates from selected workstreams into a concise set of founder decisions. |

## Acknowledgments

NyeStack draws inspiration from Lauren Tan’s pstack. Her work on verifiable engineering, independent review, and agent coordination informed this collection. [pstack at the revision used for design](https://github.com/cursor/plugins/tree/6c011afe77bfca5e31f6b007b85547565a9a4105/pstack)
