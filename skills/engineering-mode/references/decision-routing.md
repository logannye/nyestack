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

## One Codex agent

Start in the project that needs the work. Read the applicable instructions and find the normal verification command. Use ordinary checks for mechanical edits. For a clear specialist decision, open its guide directly. For mixed or unclear work use the planner. In an unfamiliar project the following commands require only Python 3.10+ and a trusted global installation.

```sh
router="$HOME/.agents/skills/engineering-mode/scripts/route.py"
python3 -IB "$router" catalog
python3 -IB "$router" plan --query "Could an older app still open exports written by the updated service?"
python3 -IB "$router" plan --fact compatibility-review
python3 -IB "$router" open assess-impact
```

For System One work start with `build-with-system-one`. The required set always includes `verify-contracts`. A task naming Jev or a System One encoder can establish use. Confirm an indirect call after tracing the real consumer, for example with `--fact system-one-build` for an encoder pipeline or `--fact jev-build` for an entire Jev application. For smaller changes use the [specific facts](../../build-with-system-one/SKILL.md). Use `--fact system-one-protocol` for concurrent delivery. After confirmation, additional suggestions require a catalog cue or a distinctive search term to avoid unrelated matches on scattered words. Run the planner separately on independent decisions expressed in other language. A search hint cannot select a mandatory guide. Natural language can miss aliases or overmatch. Use a trusted path policy and explicit requirements to cover known sources.

Use `route.py catalog --brief` for the current family sizes and `--family NAME` for specialist cues. The [mathematics](mathematics.md), [computer science](computer-science.md) and [physics](physics.md) guides link decisions to worked examples. The catalog checks guide identities, listed scripts and registered extension references in this installation. A partial installation returns 1 and identifies gaps. It cannot verify what a client loaded or authenticate locally modified files.

The first plan suggests compatibility review. Confirm the underlying decision before passing a fact. A standalone compatibility question needs no new interface design. If you are designing an API and versions can coexist, use both `--fact api-design` and `--fact mixed-versions`. The latter is conditional and cannot settle the decision by itself.

Use `show NAME` for selection metadata and tool descriptions. Where a guide has an extension, the `extensions` entry binds its fact to the reference path, SHA-256 and matching example. A confirmed fact prints the procedure to read. Each reference stem identifies the Markdown file under `references/` and its Python example under `scripts/` with hyphens replaced by underscores. Use `open NAME` to read the complete guide and its required evidence, even if the client omitted the name. Resolve relative links from the printed guide location. A tool description comes from the installed module's docstring without importing it. Review its instructions and bounds before execution. A synthetic example checks the installation. It cannot establish that a project passes. A missing guide or prerequisite blocks the governed action. Continue unrelated permitted work.

### From a question to a check

Suppose a forecast relies on cached rows. Resolve three questions separately. Which revisions were available at prediction time? Are any required records missing? Is reuse equivalent to a clean rebuild at the same cutoff? Where all three matter, run

```sh
python3 -IB "$router" plan --fact historical-prediction --fact source-coverage --fact derived-claim
python3 -IB "$router" open audit-data-exposure
python3 -IB "$router" open reconcile-data
python3 -IB "$router" open verify-incremental-computation
```

Compare the actual permitted revisions with an independent inventory. Then compare reuse with recomputation, including an eligible change and a correction received after the cutoff. Matching answers on an incomplete feed leave the forecast unsupported. A request to capitalize the heading alone needs none of those procedures.

If the task spans sessions, [checkpoint it](route-sessions.md#resume-one-agents-work). Never convert a progress note into a favorable review. Report the subject, evidence, failed checks and unresolved prerequisites.

## Read the plan

- `required` is additive. Explicit assignments, protected path matches, recognized task directives and incidents, imported requirements and confirmed facts all count. Some facts need a specific active decision. The planner follows those relationships to closure. Ordering constraints only sequence active work. The compatibility name `comment-code` also opens `enforce-lint-rules`.
- `decisions` gives each reason, guide and tool hashes, expected evidence, exclusions and conditions to revisit. Read the actual guides in full and carry out their checks. A digest identifies bytes. It cannot establish that a check ran.
- `inspect` ranks possible decisions. Check the matched terms against the task. Answer relevant `questions` from observations and rerun with confirmed `--fact` IDs or `--require NAME`. Review each independent decision separately if a strong match obscures another. The English search weights rarer terms and multiword phrases, downweights file terms, breaks ties by name and filters scores below one third of the strongest match in each search. Up to 16 opening clauses are also checked individually for strong decision phrases. One distinct leading match from each such question gets priority. All clauses still contribute to the overall search. Use separate queries for a long list of decisions. These scores are heuristic. The default limit of four and `--limit 0` affect suggestions only.
- `clarify` calls for inspection, including any `unapplied_facts` missing a prerequisite. Keep known requirements. `ordinary` suggests routine work such as a spelling correction. Confirm that reading against the actual task. A missed match, an unavailable guide or a planner failure cannot waive an obligation.

## Assign work

Terms describe the main decision. An optional `phrases` list in the registry adds multiword cues that must match together after normalization. A single word like “edit” in “exact edit distance” contributes no score by itself through that phrase. The computer science specialists also require a specific term, a phrase or their catalog question. This keeps broad words like “tree” and “cost” from turning a storage request into a proof task. Use `--fact` only for a confirmed obligation. For example, `query-lifting` adds both a query bound and a communication argument, while `communication-bound` alone requests the latter.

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
