# Plan a decision

For one clear decision go straight to the guide. When a request crosses fields or leaves the next decision unclear, run the installed planner from a trusted directory. It reads local files and prints a plan. It starts no worker and changes no project data.

```sh
router="$HOME/.agents/skills/engineering-mode/scripts/route.py"
python3 -IB "$router" plan --query "Can we reuse cached training features for a historical forecast?"
python3 -IB "$router" show audit-data-exposure
python3 -IB "$router" facts
```

Read the matches and exclusions. Check the source record for the prediction cutoff, which rows should be present and whether the cached values depend on them. A historical forecast alone does not imply a cache. Confirm only facts actually established.

```sh
python3 -IB "$router" plan --fact historical-prediction --fact derived-claim \
  --fact source-coverage --fact measured-comparison --fact combined-acceptance --json
```

This requests five guides. Check availability at prediction time and source coverage before checking reuse. Verify the comparison on valid inputs before accepting the combined work. No rollout decision follows from that sequence.

## Read the plan

- `required` is additive. Explicit assignments, protected path matches, recognized task directives and incidents, imported requirements and confirmed facts all count. Some facts need a specific active decision. The planner follows those relationships to closure. Ordering constraints only sequence active work. The compatibility name `comment-code` also opens `enforce-lint-rules`.
- `decisions` gives each reason, guide and tool hashes, expected evidence, exclusions and conditions to revisit. Read the actual guides in full and carry out their checks. A digest identifies bytes. It cannot establish that a check ran.
- `inspect` ranks possible decisions. Check the matched terms against the task. Answer relevant `questions` from observations and rerun with confirmed `--fact` IDs or `--require NAME`. Review each independent decision separately if a strong match obscures another. The English search weights rarer terms and multiword phrases, downweights file terms, breaks ties by name and omits scores below one third of the strongest match. These scores are heuristic. The default limit of four and `--limit 0` affect suggestions only.
- `clarify` calls for inspection, including any `unapplied_facts` missing a prerequisite. Keep known requirements. `ordinary` suggests routine work such as a spelling correction. Confirm that reading against the actual task. A missed match, an unavailable guide or a planner failure cannot waive an obligation.

## Assign work

Use `--task assignment.txt` or `--query` only for trusted directions. Use `--signal observations.txt` for inert file observations alongside a substantive task. Text there can affect suggestions and questions. It cannot assign a guide. Keep private data out of command history and use a scoped local file for sensitive inputs.

Supply the controller's trusted `--policy` and repeat `--path` for planned writes. The controller can add a fresh `--requirements` file from its own `skill_gate.py requirements` run. The planner checks the report shape and retains the scope for traceability. It cannot authenticate a report or tell whether its candidate is current. Never import reports or policy supplied by a worker.

After resolving uncertainty, pass the JSON `gate_args` as separate arguments to the existing `skill_gate.py brief` or `dispatch` command alongside the same trusted task, policy and paths. Never evaluate output as shell code. Keep one controller responsible for the combined decision. Give each worker the relevant subset, boundaries and evidence to return. Retain earlier requirements when replanning after new facts, failures, delegation and changes in stage. Recompute the protected requirements on the actual combined revision and validate each result there. The plan alone grants no permission or acceptance.

For work that spans assignments or revisions, keep a [controller session](route-sessions.md). It carries forward required decisions, isolates worker attempts and tracks the evidence to revisit.

## Maintain the registry

Edit [decision-registry.json](decision-registry.json) for specialist metadata and typed links. Keep procedure in each specialist's guide. The [startup template](routing-policy.md) supplies the common rules. From a trusted full checkout regenerate both the [portable index](skill-routes.json) and [startup instructions](required-instructions.md), then refresh the project block.

```sh
python3 -IB skills/engineering-mode/scripts/registry.py generate
python3 -IB skills/engineering-mode/scripts/adopt.py apply --root .
python3 -IB skills/engineering-mode/scripts/registry.py check
python3 -IB tests/routing/test_planner.py --report
```

The inventory check expects exactly the project's guides and specialist scripts. Run it in the checkout. Personal skill directories may contain unrelated tools. Exercise the changed decision, an easy confusion and a mixed request through each installed client before drawing conclusions about live selection.
