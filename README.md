# NyeStack

**Agent skills and Lean proofs for cumulative scientific discovery and software engineering.**

[Try it](#try-it) · [Discovery charter](docs/discovery-charter.md) · [How discovery compounds](#how-discovery-compounds) · [Roadmap](#research-roadmap) · [Formal capabilities](#formal-capabilities) · [Guide map](examples/verification/assurance/GuideMap.md) · [Install](#install) · [Engineering](#verifiable-coding-and-systems-engineering) · [Working with agents](#working-with-agents) · [Skill directory](#skill-directory)

How could a theorem proved today find its first application in a field that doesn’t exist yet?

NyeStack is a collection of 215 skills for Codex and Claude Code. Agents use them to divide hard problems into smaller questions, search for proofs and challenge each other’s results. The [Epistemic Engine](#epistemic-engine) gives a precise account of what a proof establishes. The [Research Atlas](#search-in-both-directions) helps agents find where that proof could matter next.

We want an autonomous reasoning system that can uncover and prove the deep structures, symmetries and laws shared across all formalizable fields. Every investigation should ask what made the result possible, which assumptions can be removed and what a different field could now prove. A counterexample can reveal exactly where a law stops.

The [discovery charter](docs/discovery-charter.md) sets the direction for all three components. [Three linked maps](docs/discovery-charter.md#three-maps-of-the-same-knowledge) let a researcher start from a discipline, a shared structure or a missing proof and reach the other two. The [common grammar](docs/discovery-charter.md#the-common-grammar) keeps the meaning of each question fixed while agents try new representations. Explore the [landscape of possible questions](docs/discovery-landscape.md). The fields are examples. The standard for formal knowledge is a machine-checked argument under explicit assumptions.

## Try it

From a trusted NyeStack checkout, run these examples with Git and Python 3.10 or later. They use local fixtures and need no agent account, network connection, or Atlas.

**Can three safe changes break startup?**

```sh
python3 -IB skills/engineering-mode/scripts/try_composition.py
```

Three agents each add a startup dependency. Every change works alone. Every pair works. Together, A waits for C, C waits for B, and B waits for A. The [combined check](skills/engineering-mode/references/verification-gate.md#try-a-combined-change) prints `pass` for the seven smaller combinations and `hold` for `ABC`.

**Can a vote count predict consensus?**

```sh
python3 -IB skills/engineering-mode/scripts/science.py network \
  skills/engineering-mode/examples/network.json skills/engineering-mode/examples/observations.json
```

Four people sit in a ring. At each step, one person chosen uniformly at random copies their clockwise neighbor’s vote. Both `1100` and `1010` start with two votes on each side. The probability of agreement within two steps is **1/8** for the first arrangement and **1/4** for the second. Counting neighboring disagreements as well as votes recovers both predictions in a smaller model. [See why that repair fails on a six-person ring](skills/verify-coarse-graining/references/method.md#challenge-the-reduction).

## How discovery compounds

### One proof, three fields

A database engineer, a researcher studying collective behavior and a mathematical physicist all have a reason to ask the same question. **What information can we safely discard?**

If two allowed states look identical after compression but require different answers, no deterministic function of the summary can always recover the answer. [One Lean proof](examples/verification/capability/Pilot.lean#L17-L37) turns any such pair into a proof of impossibility. A search program can propose the pair. A checker backed by that theorem verifies the witness.

| Field | What the summary loses | What the receiving proof establishes |
|---|---|---|
| [Database recovery](examples/verification/capability/Pilot.lean#L48-L71) | A missing row and a deleted row look the same until a late update arrives. | Keeping the maximum revision for the key lets replay resume correctly for any sequence of later events. |
| [Collective behavior](examples/verification/capability/Pilot.lean#L100-L158) | Start with two votes for 1. One of four possible updates leaves a single 1 in the adjacent case, compared with two of four in the alternating case. | Distinguishing adjacent from alternating pairs preserves the counts of paths that reach a single 1 at or before any given step. |
| [Kinetic theory](examples/verification/capability/Pilot.lean#L73-L98) | Two lists of velocities agree on the count, sum and sum of squares. Their sums of cubes are 0 and 120. | Restrict every velocity to −2 or 2 and the sum of cubes equals four times the sum. The old counterexample fails the new domain check. |

The same proof rules out all three summaries. Each repair needs its own proof. The examples were chosen to illustrate transfer. We want agents to discover connections like these on unfamiliar problems. [Replay the proofs locally](#formal-capabilities).

### The discovery flywheel

1. **Pose a precise question.** A researcher sets the goal, admissible assumptions, evidence standard and budget. Agents use [NyeStack’s planner](skills/engineering-mode/references/decision-routing.md) to select skills and pursue independent approaches in parallel.
2. **Find the missing idea.** Work backward from the target. Try a [proof reduction](skills/plan-proof-reductions/SKILL.md), [invent an auxiliary lemma](skills/synthesize-auxiliary-lemmas/SKILL.md) or find a counterexample that forces a better definition. Record exactly what would unlock each stalled argument.
3. **Prove what another agent will rely on.** The [Lean library](examples/verification/capability/README.md) gives each method an explicit contract. Lean checks each proposed proof against its target. A [verified checker](examples/verification/capability/Capability.lean#L21-L35) can also establish a result from a certificate produced by an untrusted solver.
4. **Connect the result to other problems.** The [Research Atlas](skills/engineering-mode/references/knowledge.md#connect-formal-work-to-the-private-research-atlas) helps agents [search in both directions](skills/engineering-mode/references/discovery.md). A question can find a method. A new method can find questions that have been waiting for it. The hard part is recognizing the match when the two fields share no vocabulary.
5. **Prove the new application.** Translate the original question, discharge every premise and return the answer in the recipient’s own terms. Keep the [exact dependencies](skills/engineering-mode/references/knowledge.md) so that a correction reopens the affected uses and preserves independent proofs.

A useful theorem can become **new machinery for the agents themselves**. For example, an agent could turn the test above into an algorithm for finding the smallest sufficient summary of a finite system. Prove that the algorithm terminates, preserves the answer and really finds a minimum, and every project with a compatible problem gains a new tool.

### Search in both directions

A database researcher might search for “deletion” and never encounter a result about “flux.” A more useful search asks which states the observation makes indistinguishable and which distinctions the answer needs. The same question arises in [feedback control](skills/verify-regulation/references/Regulation.lean) when two states require incompatible actions.

Four records let the next agent check a proposed connection.

| Part of a proposed use | Question it answers |
|---|---|
| Result | What follows, for which inputs, under which assumptions? |
| Requirement | What exactly does another argument, experiment, or implementation need? |
| Adapter | How do the definitions, units, witnesses, or versions correspond? What checks that translation? |
| Use | Which result did this project actually rely on, for what purpose, and what did it verify here? |

This gives agents a way to prioritize new research. If several arguments need the same missing inequality, try proving it once in a form they can all use. If a counterexample breaks the proposed inequality, identify which approaches it rules out and which questions remain open. After a successful application, ask which assumptions you can remove.

### Follow a result into the next project

Color every edge of a complete graph red or blue. Five vertices can avoid a monochromatic triangle. Six force one. A [later Lean proof](examples/verification/formal/RamseyLarge.lean) imports that threshold and proves the criterion for every graph size. The [reuse test](tests/check_math_consumer.py) withdraws the imported proof. A second proof still supports the threshold, but the later argument needs a fresh check against the proof it will actually use.

### What ships here

NyeStack includes the research guides, [proof planner](skills/plan-proof-reductions/references/plan.md), and [replay examples](examples/verification/README.md#reuse-across-tasks). The [project evidence store](skills/engineering-mode/references/knowledge.md) tracks claims, alternative proofs, and dependencies. A project can replay the evidence, [bind it to the exact file and intended use](skills/engineering-mode/references/knowledge.md#bind-an-output-to-a-consumer), and trace which decisions a withdrawal affects.

The owner configures the private Atlas separately. Each project retains the original claims, assumptions, proofs, inputs, tool versions and replay instructions. It records failed approaches and open questions alongside the answers. The Atlas indexes permitted descriptions and points back to the evidence. A promising analogy, a citation and a checked use have different meanings. Installation grants no access to private research. Each receiving project decides what it can rely on.

### Find the next step

An agent can start with one question, inspect the assumptions behind a candidate and follow its connections to other fields. The first command below returns a bounded preview. The second shows which declarations use a shared law. The third lists open roadmap items whose prerequisites are in place.

```sh
s=skills/engineering-mode/scripts
python3 -IB "$s/proof_library.py" explore --question P05 --view brief
python3 -IB "$s/navigate.py" impact invariant-transfer
python3 -IB "$s/navigate.py" next
```

Keep the search snapshot to [expand a single record](skills/engineering-mode/references/machine.md) or continue a list. A connection gives the agent a question to investigate. Only the receiving project can establish that the result applies. Omit `--view brief` for the original full view.

### Research roadmap

The [shared development roadmap](ROADMAP.md) gives the work order, owners and acceptance tests. Protect the formal foundation and independent replay in Phases 0–1. Focus on Phases 2–5. Phase 6 stays on hold.

The [seven transformations](ROADMAP.md#seven-transformations-for-discovery) start with an executable handoff, coordinated workers on many machines and search by mathematical structure. The [development walkthrough](skills/engineering-mode/references/frontier.md) shows how to resume a question, retrieve candidate matches and recover a lost reply under one owner. Its planner checks that `python3`, `ssh-keygen`, `lean` and `leanchecker` are on the controller’s `PATH` even for a synthetic search. Each receiving project still checks the mathematics.

Use the [parallel research workflow](docs/parallel-research.md) for every sprint. Start checking a candidate while other searches continue. Track how long it takes to reach the first verified result and to close the entire loop.

**Build composition and research memory together first.** A result in one project should reopen a waiting question in another. Find it from each of the three maps, [compose the methods](examples/verification/capability/Applications.lean), prove the translation and return a checked answer. Refuse a nearby invalid match. Withdraw a dependency, retain any independent proof and reconstruct the outcome on restart.

Then turn recurring reasoning into [verified procedures](skills/engineering-mode/references/Extraction.lean). Ask agents to invent a law, show its limits and use it on an independently chosen problem in another field.

### How will we know it works?

People set the mission, authority, budget and stopping conditions. Within them, agents should choose their own intermediate questions, invent concepts and prove new consequences. Record which connections the agents discovered and which ones people supplied.

A proof about a model establishes what follows from its equations. Whether those equations describe nature is a separate question. A proof of an algorithm covers running software only to the extent that the [connection to the implementation](skills/verify-contracts/SKILL.md) has been established. Novelty and scientific significance need a separate assessment against prior work.

**The test of compounding is what the next investigation can solve.** Compare the full system with a searchable library, a library of checked results and a strong solver working from scratch. Give each the same new questions, permitted inputs, tools and budget. Charge for discovery, verification, storage and corrections. Then [withhold earlier contributions](skills/engineering-mode/references/engine-qualification.md) and allow rediscovery. If a simpler approach still solves the same problems, the network has more connections but has yet to demonstrate an advantage.

## Formal capabilities

The [Lean intake guide](skills/engineering-mode/references/intake.md) connects 165 foundational questions to pinned library declarations. Search by the observation a map preserves, inspect a proof’s dependencies, or resume a question with its missing hypotheses intact. Withdrawing a premise shows which proofs need another check.

For example, two statistical experiments can recover one another without recovering each individual sample. Their decision risks still agree. NyeStack checks the common decoder, derives the risk equalities and tests a tempting shortcut that fails when both divergences are infinite. A separate search result can suggest where to try this argument next. Each new application needs its own receiving proof.

NyeStack and the Epistemic Engine use [one Lean environment](docs/lean-environment.md). The [lock](skills/engineering-mode/references/lean-environment.json) identifies the compiler, checker and bundled libraries. Every imported claim still needs a checked application to the receiving goal.

Run from the repository root with Python 3.10 or later, Elan and the pinned Lean 4.37.1 release installed. Check the distribution before replaying the public library.

```sh
python3 -IB skills/engineering-mode/scripts/lean_environment.py check --root . --lean "$(elan which lean)"
python3 -IB examples/verification/capability/check.py
```

The command builds and replays 12 modules in a fresh directory. It prints the compiler identity and a digest for each input. The public examples run without the Atlas or Epistemic Engine.

| Step | What the consumer can check |
|---|---|
| [Declare](examples/verification/capability/Capability.lean) | Which inputs are allowed, what an answer must establish, and whether a search may abstain. |
| [Apply](examples/verification/capability/Applications.lean) | Whether the proposed term answers the original question in this context using currently permitted declarations. |
| [Compose](examples/verification/capability/Binding.lean) | Whether each premise is discharged and the second step uses the witness returned by the first. |
| [Challenge](examples/verification/capability/Controls.lean) | What happens after changing the goal, binder, context, revision or allowed references. |

### What survives a change?

Can a triangle have two vertices with no edge between them? One proof derives a contradiction from six clauses. Another counts all eight assignments. Both prove the same graph statement. Break one resolution step and the counting proof still works. Change the shared formula and both paths need review.

```sh
python3 -IB skills/engineering-mode/scripts/assurance.py show solve-constraints
python3 -IB skills/engineering-mode/scripts/assurance.py impact Resolution
python3 -IB skills/engineering-mode/scripts/assurance.py impact BooleanProblem
python3 -IB examples/verification/assurance/check.py
```

The [guide map](examples/verification/assurance/GuideMap.md) connects 33 guides and one transfer trial to 204 named declarations. Each entry identifies a checkable part of the task, shows a concrete application and gives a reason to withhold or reopen a result. The [combined replay](examples/verification/assurance/README.md) checks the proof paths, tests a new use in game theory and compares a SQLite recipient with the Lean model after each action. These checks cover the specified claims. Many decisions in the 215 guides still require judgment or evidence from the world.

### Reuse a mathematical foundation

Suppose an agent must produce a program for `2x + 1`. The [synthesizer](skills/engineering-mode/references/Synthesis.lean) records an input that rejects each wrong candidate. It accepts an affine program only after proving the equation for every natural input. The [compiler](skills/engineering-mode/references/Extraction.lean) produces five words. The [receiving capability](examples/verification/foundations/SynthesisUse.lean) returns those words with a proof about their execution. Exhausting a smaller list leaves the wider question open.

For a scientific question, [search by field or mathematical structure](docs/foundations.md). Try `python3 -IB skills/engineering-mode/scripts/proof_library.py explore --question M30` or add `--proofs` to a planner request. Inspect which observations survive a translation, then replay the law in its own environment and check a typed use in the destination. The [operating guide](skills/engineering-mode/references/science-foundations.md) also covers finding open premises, trying a generalization and reopening stale applications.

The [proof library](skills/engineering-mode/references/foundations.md) connects twelve mathematical and computational foundations to applications and counterexamples. Search by the conclusion you need, inspect the premises and replay the proof in a clean Lean environment. The installed package includes the pinned example sources.

```sh
python3 -IB skills/engineering-mode/scripts/proof_library.py find --query "forward error"
python3 -IB skills/engineering-mode/scripts/proof_library.py show semantics compilation synthesis
```

The [discrete contracts](skills/engineering-mode/references/discrete.md) cover 21 questions about programs, algorithms and decisions. For example, a canceled task can still hold a buffer. The lifetime proof follows the pending read through its final return. The installed checker rejects a trace that frees the buffer early.

The [transfer examples](skills/engineering-mode/references/transfer.md) ask what an answer must preserve across tasks. Two histories can agree on the next observation and disagree on the second. A detector that separates their expected counts retains every forecast in the example. A detector that pools both outcomes loses that information.

The [finite systems](skills/engineering-mode/references/systems.md) show why the choice of observation matters. Two rings with two votes each reach agreement within two ticks with probabilities of 1/8 and 1/4 under the same update rule. The proof library also connects an identification problem to a feedback law, distinguishes a sustainable policy from a dead end and checks changes of probability law on observed prefixes.

The [model examples](skills/engineering-mode/references/models.md) show how a three-state cycle can carry a current that disappears under every binary observation. Other examples reconstruct a potential from derivatives, recover labeled counts from symmetry classes and prove an eventual hitting probability from all finite deadlines.

The [inference examples](skills/engineering-mode/references/inference.md) ask what two worlds can hide behind the same sample. For a learner with an unknown label on one input, five draws meet the stated failure budget. Four cannot. The proof covers all learners in the finite coin model and shows exactly where the strict error threshold matters.

The [arithmetic and computation examples](skills/engineering-mode/references/arithmetic.md) show why the order of quantifiers matters. One polynomial has a root modulo every positive integer and no rational root. A separate proof shows exactly how a coding bound changes when the sender can see the decoder’s private information.

### Epistemic Engine

The Engine represents the precise question, transformations, derivations and missing premises behind a proposed connection. The Atlas helps find candidates and affected projects. NyeStack organizes the agents that pursue, challenge and check them. Each recipient verifies its own application. The [charter](docs/discovery-charter.md#how-a-connection-becomes-usable) sets out what must travel with it.

Before repeating deterministic work, an agent can [check a proposed restart](skills/engineering-mode/references/transfer.md#check-a-proposed-restart). The check keeps the original order and charges. A complete empty answer differs from a missing one. A withdrawn result reopens the call. The agent still needs separate permission to run it.

The [read-only integration](skills/engineering-mode/references/engine-read.md) checks one formal answer at a receiver-selected checkpoint. A journal read rebuilds support, replays the signed Lean proposition and returns a compact receipt. A withdrawal invalidates dependent versions. Using a replacement requires a fresh selection. Trial outcomes, measurements and search scores cannot supply a proof.

```sh
python3 -IB skills/engineering-mode/scripts/engine_read.py describe
LEAN_BIN="$(ELAN_TOOLCHAIN=leanprover/lean4:v4.37.1 elan which lean)"
python3 -IB tests/check_engine_read.py --lean "$LEAN_BIN"
python3 -IB tests/check_engine_use.py --lean "$LEAN_BIN"
python3 -IB tests/check_project_fence.py --lean "$LEAN_BIN"
python3 -IB tests/check_engine_methods.py --lean "$LEAN_BIN"
python3 -IB tests/check_method_work.py --lean "$LEAN_BIN"
python3 -IB tests/check_ranked_search.py --lean "$LEAN_BIN"
```

The public exercises use a small arithmetic theory. The [reader laws](skills/engineering-mode/references/EngineRead.lean) and [typed application](examples/verification/engine/ReadCapability.lean) connect a checked answer to a downstream capability. The receiver chooses the theory, read authority, checkpoint and interpretation.

A [project controller](skills/engineering-mode/references/engine-use.md) can separately approve one local artifact registration. It seals the exact proof application, checks the current worker assignment and replays the receipt on read. If a reply is lost, look up the original operation. A correction requires a fresh application. The [Lean model](skills/engineering-mode/references/ProjectUse.lean) proves preservation of committed results. The interruption tests cover the SQLite adapter under the stated host assumptions.

The [Phase 0 clients](examples/verification/assurance/Interop.md) reconstruct applications over an explicit context, import dependent arguments, check a proof against a selected ledger history and return the resulting proof bytes. [Replay the exchange](examples/verification/assurance/README.md#engine-replay) locally with the matching release and Lean 4.37.1. The [earlier clients](examples/verification/capability/README.md#replay) remain available for their original source snapshots.

### Apply and improve a method

A [method application](skills/engineering-mode/references/engine-methods.md) can leave an ordered list of premises. One substitution must satisfy every use of a shared witness. The receiver plans the remaining work, then rechecks the exact proof and context. A change of evidence reopens the affected use. The public tests cover the work planner and refusal of unapproved method libraries. Replaying external records requires separately obtained, pinned Engine modules.

The [ordered table example](tests/check_ranked_search.py) asks whether two implementations agree on trees of every finite depth. The initial observation loses information. The search exhibits the loss and constructs an intermediate representation. Lean checks both projections and their shared output. Reversing two arguments gives a concrete counterexample. A separate example applies the same [induction principle](skills/engineering-mode/references/Images.lean) to parity with three children. Search limits leave a question open.

### What can an agent recover from a summary?

Two states can look identical and require different answers. The [observation receiver](skills/engineering-mode/references/engine-observation.md) certifies a decoder for a finite formal model and exhibits a pair of states that proves the smallest possible one-sided error. In the [two-bit example](examples/verification/engine/Resolution.lean), every translated step agrees. The hidden bit still prevents exact reconstruction. A second example shows how the error grows with the number of steps.

The same question matters when resuming work. A missing row and a deleted row look alike until a delayed update arrives. The [checkpoint example](examples/verification/engine/Window.lean) retains the revision and proves agreement with cold replay for every future suffix. The [public SQLite test](tests/check_observation_cut.py) checks the local cache against that model, including interruption, a late writer and an expired grant.

### How can a strategy improve?

A checked proof can close a new question through a typed application. Changing how agents search requires a separate [comparison](skills/engineering-mode/references/engine-qualification.md). Freeze the external questions and rivals before starting. Record every attempt, including skipped questions, failures, withdrawals and restorations. The observer checks each workload against each rival and retains the current strategy on a tie or regression.

The [removal checker](skills/engineering-mode/references/Erasure.lean) distinguishes dependencies in a proof from information used to discover it. A later answer can survive through another proof, or a worker can rediscover what was removed. The [examples](examples/verification/engine/Rollout.lean) show why an identical final state, a higher total score or a lower bill can each be misleading. A favorable comparison sends a proposal for review. Only an owner can authorize a change.

## Verifiable coding and systems engineering

Start with a promise someone can check from outside the implementation. For a reservation service, a batch must succeed in full or leave the balance unchanged. A client that loses the reply must be able to retry without reserving the same units twice.

With six units available, `[3, 0, 3]` should leave zero. The batch `[3, 0, 4]` should leave six. The [Lean proof](examples/verification/formal/Batch.lean) imports the rule for one reservation and proves the result for lists of any length. The [SQLite tests](tests/test_reservation_service.py) check the actual command, balance, and journal. They also demonstrate a stale writer losing a debit while using the correct arithmetic.

| Engineering decision | What to check |
|---|---|
| Architecture and interfaces | [Map the guarantee](skills/map-guarantees/SKILL.md) to every writer and reader. Include old clients, queued data, backfills, and rollback versions. |
| Implementation | Isolate the [critical decision](skills/design-verified-core/SKILL.md), specify its inputs, and [connect the proof to the code](skills/verify-contracts/SKILL.md). Turn recurring, detectable mistakes into [diagnostics with a fix and a recheck command](docs/required-skills.md#run-actionable-source-checks-while-editing). |
| Concurrency and recovery | [Model the protocol](skills/verify-protocol/SKILL.md), then exercise conflicting writes, lost replies, and interrupted commits against the real adapter. Read the durable state independently. |
| Low-level behavior | Check [memory lifetime, atomic ordering, access rights, data flow, and numeric error](#check-low-level-behavior). Challenge each check with a defect and a valid alternative. |
| Integration | [Compose the guarantees](skills/compose-guarantees/references/contracts.md) on the combined revision. Run the [user journey](skills/verify-journey/SKILL.md) and inspect the actual result. Retry a reservation after losing the reply and count the debits. |
| Production | Test [capacity](skills/map-service-capacity/SKILL.md) under a stated workload, [qualify the exact package](skills/qualify-release/SKILL.md), and use [canary and recovery checks](#operate-a-production-service) to decide when to advance or stop. |

### What earns a pass

An enrolled project defines its promises and required checks in trusted policy. The [verification gate](skills/engineering-mode/references/verification-gate.md) matches evidence to the candidate, target, stage, and current plan. Missing, failed, or stale evidence holds the decision. The project controls who can supply observations and enforces the decision at merge or release.

Run these from the checkout to see the controls in action.

```sh
python3 -IB skills/engineering-mode/scripts/try_gate.py
python3 -IB skills/engineering-mode/scripts/try_specialists.py
python3 -IB skills/engineering-mode/scripts/try_specialists.py derived-view --inputs
```

- [Settings](skills/engineering-mode/references/verification-quickstart.md) follows a write from `hold` to `pass` after an independent readback. Adding a restore requirement on the same commit returns it to `hold`.
- [Ten systems checks](skills/compose-guarantees/references/systems.md) exercise good and defective observations. Connect your own observer before applying them to a real service.
- [A refreshed dataset](skills/compose-guarantees/references/systems.md#check-a-derived-view) shows how a cache and a full rebuild can agree when both missed the same correction.

See the [verification examples](examples/verification/README.md) for the Git, SQLite, Lean, and TLA+ exercises. The [project adoption guide](skills/engineering-mode/references/project-adoption.md) explains how to inspect coverage and check an artifact at its destination. NyeStack’s own [enrolled guarantees](.nyestack/guarantees.json) cover Python diagnostics and [source coverage](.nyestack/contracts.json).

## Working with agents

For formal discovery, start with the [charter](docs/discovery-charter.md) and [current milestone](ROADMAP.md#first-milestone-across-all-three-components). Ask what other questions the result could answer and what proof is still missing.

You set the direction, decide what would count as success, and judge whether the assumptions make sense. Agents can explore alternatives, implement them, and challenge each other’s results. A verifier checks a specific claim within its stated scope.

After [installing](#install), start with one agent. In Codex use `$engineering-mode`. In Claude Code use `/engineering-mode`. For a single decision, call the specialist directly.

```text
$engineering-mode Add CSV export to the dashboard. Download the file
through the UI and compare its rows with the active filter.

$engineering-mode Can this measurement distinguish the two states?
Search prior results, give me the strongest counterexample you can find,
and separate what we can prove from what needs an experiment.

$architect-systems Search and index rebuilds share a worker pool.
Trace both jobs and tell me where requests would queue if we split them.
Review only.
```

For mixed requests, the [planner](skills/engineering-mode/references/decision-routing.md) suggests guides. The agent checks the facts before choosing. For example, reusing cached features in a historical forecast requires checking what was knowable at prediction time before checking the cache.

```sh
python3 -IB skills/engineering-mode/scripts/route.py plan \
  --query "Can we reuse cached training features for a historical forecast?"
python3 -IB skills/engineering-mode/scripts/route.py plan \
  --fact historical-prediction --fact derived-claim --json
```

### Running an agent fleet

[Split independent tasks](skills/coordinate-workers/SKILL.md) when they have clear inputs and checks. Give each worker a scope, a budget, and an expected result. Reserve time for independent review. One integration owner checks the combined outcome and accounts for failed or interrupted work.

A [session](skills/engineering-mode/references/route-sessions.md) tracks assignments, dependencies, and the next check. The [launcher](docs/required-skills.md#at-worker-dispatch) can supply required guides and record delivery. Review what the worker actually did separately. The [fleet guide](docs/fleet-guide.md) follows a search service through design, testing, rollout, and recovery.

Before increasing autonomy, [compare agents on the same tasks](tests/routing/README.md#qualify-a-routing-change). Track missed assignments, retries, incorrect approvals, and results that still require human judgment. The [live qualification suite](skills/qualify-agent-workflows/references/live-qualification.md) requires an explicit run. The repository tests use offline fixtures.

For a longer project, see [how to measure accepted work](docs/agent-throughput.md), the [Rosalind pilot](docs/rosalind-pilot.md), and the [design for distributed scheduling and rollout](examples/verification/DESIGN.md). You supply the agent runtime and decide which tools and environments it can access.

## Install

The skills CLI requires Node.js 22.20 or later and Git. Choose a global install for personal use or a project install for a team. To install the revision you’re reading from a local NyeStack checkout, replace `logannye/nyestack` with its absolute path. The GitHub commands use the default branch.

### Install globally for Codex and Claude Code

```sh
npx --yes skills@1.10.0 add logannye/nyestack --global --agent codex claude-code --skill '*' --yes
npx --yes skills@1.10.0 list --global --agent codex
npx --yes skills@1.10.0 list --global --agent claude-code
```

Start a **new chat** and look for `$engineering-mode` in Codex or `/engineering-mode` in Claude Code. If an older version appears, check for overlapping project and personal copies.

### Install in one project

From your project root, omit `--global`. You can select one client after `--agent` or replace `'*'` with skill names such as `verify-journey verify-contracts`.

```sh
npx --yes skills@1.10.0 add logannye/nyestack --agent codex claude-code --skill '*' --yes
npx --yes skills@1.10.0 list --agent codex
npx --yes skills@1.10.0 list --agent claude-code
```

For a GitHub install, commit the generated `skills-lock.json`. Restore the locked versions in a fresh checkout with `npx --yes skills@1.10.0 install --agent codex claude-code --frozen-lockfile`. See the [skills CLI](https://github.com/vercel-labs/skills) and [Agent Skills specification](https://agentskills.io/specification).

### Make the workflow the default

After a global install, preview the [shared instructions](docs/required-skills.md). Review the proposed changes before applying them. Add `--codex-only` to each command for Codex alone, or replace `--personal` with `--root .` to manage a project. Repeat after upgrades and start a fresh session.

```sh
adopt="$HOME/.agents/skills/engineering-mode/scripts/adopt.py"
python3 -IB "$adopt" preview --personal
python3 -IB "$adopt" apply --personal
python3 -IB "$adopt" check --personal
```

Adoption installs instructions. Each repository sets up its own [required checks](docs/required-skills.md#enroll-a-verifiable-promise). For NyeStack contributions, see [capability coverage](docs/capabilities.md), [target replay](docs/target-replay.md), and [PR handoff](docs/required-skills.md#handoff-for-a-nyestack-pr).

## Skill directory

| Area | Jump to a family |
|---|---|
| Software | [Design](#design-the-change) · [Implementation](#build-and-integrate) · [Systems](#check-low-level-behavior) · [Verification](#carry-a-guarantee-from-design-into-production) · [Operations](#operate-a-production-service) |
| Teams | [Delegation](#choose-and-delegate-work) · [Review](#verify-and-review) · [Maintenance](#maintain-the-product-and-the-team) |
| Research | [Studies](#conduct-scientific-research) · [Machine learning](#investigate-machine-learning-results) · [Scientific verification](#verify-a-scientific-result) · [Publication](#review-and-publish-research) |
| Formal work | [Mathematics](#work-on-a-mathematical-problem) · [Computer science](#theoretical-computer-science) · [Physics](#physics-research) · [Physical theories](#formalize-a-physical-theory) |
| Models and applications | [Control](#study-feedback-and-regulation) · [Collective dynamics](#study-interacting-systems) · [System One](#build-with-system-one-models) · [3D](#draw-render-and-interact-with-a-model) · [Assessments](#build-assessments-benchmarks-and-simulations) |

### Design the change

| Skill | Use it to |
|---|---|
| [engineering-mode](skills/engineering-mode/SKILL.md) | Route an engineering request and verify that it reached the requested delivery stage. |
| [architect-systems](skills/architect-systems/SKILL.md) | Decide where work runs, waits and commits. Find the first constraint, predict the next one and explain when to revisit the design. |
| [engineer-databases](skills/engineer-databases/SKILL.md) | Check what a database promises its callers. Choose a model, verify query results and costs, and plan a migration or recovery that preserves accepted writes. |
| [design-user-experience](skills/design-user-experience/SKILL.md) | Shape what people notice, understand and can do. Refine the layout, language, interaction and recovery in the actual product. |
| [design-interface](skills/design-interface/SKILL.md) | Compare APIs from a caller’s perspective, including ownership and recovery. |
| [enforce-architecture](skills/enforce-architecture/SKILL.md) | Make a dependency or ownership boundary executable and test that legitimate paths still work. |
| [model-domain](skills/model-domain/SKILL.md) | Represent valid states and transitions while preserving unusual legal cases. |
| [validate-boundaries](skills/validate-boundaries/SKILL.md) | Give adapters consistent semantics for missing values, units, and versions. |
| [validate-workflow](skills/validate-workflow/SKILL.md) | Observe whether a new user can succeed and recover from a common error. |
| [compare-designs](skills/compare-designs/SKILL.md) | Compare candidates with the incumbent under the same rubric and budget. |
| [design-rust-systems](skills/design-rust-systems/SKILL.md) | Decide where Rust belongs, define ownership and resource bounds, and check the component under production load. |

### Conduct scientific research

Use the [research guide](skills/engineering-mode/references/research.md) for a mixed project. Choose the skills needed for the current decision. For example, ask “Does this model win because of the new objective or because it received twice as many attempts?” A research design can end with a decisive proposed experiment.

| Skill | Use it to |
|---|---|
| [frame-research-questions](skills/frame-research-questions/SKILL.md) | Turn a puzzling observation into rival predictions and a decisive question. |
| [map-prior-art](skills/map-prior-art/SKILL.md) | Find the closest precedent and test whether a proposed contribution is distinct. |
| [invent-computational-methods](skills/invent-computational-methods/SKILL.md) | Invent methods by changing what information, computation or structure is available. |
| [develop-mathematical-theory](skills/develop-mathematical-theory/SKILL.md) | Develop conjectures, prove implications and test the necessity of assumptions. |
| [design-research-studies](skills/design-research-studies/SKILL.md) | Design controls, interventions and an analysis that distinguish rival hypotheses. |
| [audit-data-exposure](skills/audit-data-exposure/SKILL.md) | Detect leakage across related data, model selection and feedback to researchers. |
| [challenge-baselines](skills/challenge-baselines/SKILL.md) | Test whether a strong, fairly tuned rival can explain an apparent gain. |
| [run-experiment-campaigns](skills/run-experiment-campaigns/SKILL.md) | Account for experiments, retries, resources and shared feedback across agents. |
| [analyze-research-evidence](skills/analyze-research-evidence/SKILL.md) | Estimate the effect, its uncertainty and the limits of generalization. |
| [reproduce-research](skills/reproduce-research/SKILL.md) | Distinguish regenerating a plot from independently reproducing a finding. |
| [audit-paper-claims](skills/audit-paper-claims/SKILL.md) | Trace manuscript statements to their evidence and reopen those affected by changes. |

To try the [claim audit](skills/audit-paper-claims/references/records.md) in a checkout, run

```sh
cd skills/audit-paper-claims
python3 -IB scripts/check_research.py check examples/study.json examples/review.json
```

On four synthetic cases, case-weighted accuracy rises by 1/4 while equal-group accuracy falls by 1/6. The reviewed claim uses the latter. A change to its inputs reopens the dependent abstract. A separate mathematical argument has its own evidence.

### Review and publish research

| Skill | Use it to |
|---|---|
| [review-research-ethics](skills/review-research-ethics/SKILL.md) | Decide which study uses are supported and what needs oversight. |
| [challenge-research](skills/challenge-research/SKILL.md) | Give an independent scientific critique, test objections and find stronger alternatives. |
| [select-atlas-results](skills/select-atlas-results/SKILL.md) | Find original Lean results with a verified consequence beyond their originating problem, or decline to nominate. |
| [write-lean-notes](skills/write-lean-notes/SKILL.md) | Present one reviewed theorem and its consequence in a short, standalone Overleaf note. |
| [write-research-papers](skills/write-research-papers/SKILL.md) | Build a manuscript around the evidence and its limits. |
| [prepare-research-submissions](skills/prepare-research-submissions/SKILL.md) | Inspect the exact paper, supplements and responses for a venue and phase. |

For a private Atlas review, ask “Which results since the last reviewed snapshot change what we can prove about a broader problem?” Require proof replay, a serious attempt to recover the result from earlier work and an independently checked implication. A review can end with no paper. To draft a selected result, ask for a short arXiv note with a complete proof and a single-file LaTeX archive. Keep the review files private. Neither step submits anything.

Keep the [review history](skills/audit-paper-claims/references/history.md) with the claim audit. Try a missing reviewer report, a narrowed statement and a withdrawn claim. A reopened result should block its abstract while a separately supported lemma stays current.

### Investigate machine learning results

| Skill | Use it to |
|---|---|
| [study-training-dynamics](skills/study-training-dynamics/SKILL.md) | Check the implemented objective and distinguish optimizer effects from changes in the training procedure. |
| [test-scaling-laws](skills/test-scaling-laws/SKILL.md) | Challenge extrapolations with rival fits and a larger reserved scale. |
| [test-model-mechanisms](skills/test-model-mechanisms/SKILL.md) | Test explanations of learned behavior through interventions on internal representations. |
| [validate-benchmarks](skills/validate-benchmarks/SKILL.md) | Challenge shortcuts, grader errors and fragile rankings. |
| [evaluate-reasoning-agents](skills/evaluate-reasoning-agents/SKILL.md) | Separate the effects of reasoning, tool access, search and answer selection. |

In the [agent evaluation example](skills/evaluate-reasoning-agents/references/replay.md), the judge gives twice as much credit after a model and scaffold change. The number of correct answers delivered stays the same. From the repository root, replay the original attempts with

```sh
cd skills/evaluate-reasoning-agents
python3 -IB scripts/replay.py examples/plan.json examples/runs.json
```

### Choose and evaluate learning methods

| Skill | Use it to |
|---|---|
| [design-representations](skills/design-representations/SKILL.md) | Test what an embedding, symmetry or pooling choice preserves. |
| [identify-causal-effects](skills/identify-causal-effects/SKILL.md) | Identify a causal effect or bound what remains unknown. |
| [evaluate-sequential-decisions](skills/evaluate-sequential-decisions/SKILL.md) | Check feedback, policy value and unsupported actions. |
| [study-generative-models](skills/study-generative-models/SKILL.md) | Separate sample quality, coverage, conditioning and selection. |
| [study-post-training](skills/study-post-training/SKILL.md) | Check supervised tuning, preferences and reward overoptimization. |
| [stress-test-generalization](skills/stress-test-generalization/SKILL.md) | Test distribution shifts, adaptation and limits of transfer. |
| [study-data-value](skills/study-data-value/SKILL.md) | Measure the marginal contribution of data at a fixed budget. |
| [validate-scientific-ml](skills/validate-scientific-ml/SKILL.md) | Test learned dynamics, inverse problems and physical validity. |

Each of these eight guides includes a standalone Python example. Run `python3 -IB scripts/example.py` from its directory. For example, from the repository root try

```sh
python3 -IB skills/identify-causal-effects/scripts/example.py
python3 -IB skills/evaluate-sequential-decisions/scripts/example.py
```

In the first study, experience affects who sees a hint. The observed difference and the effect under conditional random assignment have opposite signs. In the second, one action was never taken after a warning. The example computes how much that missing outcome could change the decision.

For a learned solver with uncertain reference densities, the [mass balance checker](skills/validate-scientific-ml/references/balance.md) computes exact bounds and returns a worst-case state.

### Work on a mathematical problem

Start with [one mathematical decision](skills/engineering-mode/references/mathematics.md). For example, ask “I have a construction at five vertices and an obstruction at seven. What remains to prove the exact Ramsey number?” Give a single agent the missing step. If several agents join, keep one target, share common lemmas and check the final implication separately.

From the repository root, try the read-only planner. It lists the five-cycle witness once even though two upper-bound arguments need it. Add `--lanes 3` to partition the same jobs. The [snapshot walkthrough](skills/plan-proof-reductions/references/plan.md) explains how to return work, keep a failed route and resume.

```sh
python3 -IB skills/plan-proof-reductions/scripts/plan.py skills/plan-proof-reductions/examples/ramsey.json
```

#### Mathematical research

| Skill | When to use it |
|---|---|
| [resolve-problem-status](skills/resolve-problem-status/SKILL.md) | Reconcile formulations, reported solutions and the exact remaining open cases. |
| [explain-proofs](skills/explain-proofs/SKILL.md) | Explain why an existing proof works and what its key ideas reveal. |
| [plan-proof-reductions](skills/plan-proof-reductions/SKILL.md) | Show which sets of intermediate lemmas suffice to prove a target. |
| [map-formal-prerequisites](skills/map-formal-prerequisites/SKILL.md) | Locate the first missing definition, import or adapter for a theorem. |
| [synthesize-auxiliary-lemmas](skills/synthesize-auxiliary-lemmas/SKILL.md) | Invent an intermediate claim that repairs a blocked inference. |
| [transfer-proof-methods](skills/transfer-proof-methods/SKILL.md) | Transport a proof technique across domains and isolate its first obstruction. |
| [search-formal-proofs](skills/search-formal-proofs/SKILL.md) | Construct a replayable proof term for a fixed formal goal within a budget. |
| [lift-computational-certificates](skills/lift-computational-certificates/SKILL.md) | Prove that a computation certifies the original mathematical claim. |

#### Finite structures and games

| Skill | When to use it |
|---|---|
| [justify-symmetry-reductions](skills/justify-symmetry-reductions/SKILL.md) | Justify a symmetry quotient and recover labeled counts. |
| [prove-extremal-bounds](skills/prove-extremal-bounds/SKILL.md) | Match a construction to a universal obstruction for a sharp extremal bound. |
| [analyze-minimal-counterexamples](skills/analyze-minimal-counterexamples/SKILL.md) | Justify minimality and extend a reduced solution to the original object. |
| [certify-game-strategies](skills/certify-game-strategies/SKILL.md) | Certify a strategy against every legal reply with the right information. |

#### Number theory

| Skill | When to use it |
|---|---|
| [prove-arithmetic-reductions](skills/prove-arithmetic-reductions/SKILL.md) | Prove a divisibility, congruence or descent reduction on integers. |
| [analyze-local-global-obstructions](skills/analyze-local-global-obstructions/SKILL.md) | Audit local obstructions and lifts to global rational or integral points. |
| [bound-arithmetic-sums](skills/bound-arithmetic-sums/SKILL.md) | Control main terms, cancellation and errors in arithmetic sums. |
| [bound-diophantine-approximation](skills/bound-diophantine-approximation/SKILL.md) | Test whether approximation quality yields irrationality or transcendence. |
| [audit-sieve-arguments](skills/audit-sieve-arguments/SKILL.md) | Decide what a sieve estimate implies about primes or surviving integers. |

#### Algebra and geometry

| Skill | When to use it |
|---|---|
| [compare-algebraic-structures](skills/compare-algebraic-structures/SKILL.md) | Verify morphisms, presentations and equivalences of algebraic structures. |
| [decompose-representations](skills/decompose-representations/SKILL.md) | Decompose an action into representations over the specified field. |
| [analyze-geometric-fibers](skills/analyze-geometric-fibers/SKILL.md) | Check how a geometric property behaves under specialization. |
| [trace-homological-arguments](skills/trace-homological-arguments/SKILL.md) | Trace homology, differentials and unresolved extensions through a diagram. |
| [certify-geometric-realizations](skills/certify-geometric-realizations/SKILL.md) | Certify simultaneous coordinates, distances and boundary constraints. |
| [verify-topological-invariants](skills/verify-topological-invariants/SKILL.md) | Prove invariance and determine what an invariant can distinguish. |

#### Analysis and dynamics

| Skill | When to use it |
|---|---|
| [justify-analytic-transforms](skills/justify-analytic-transforms/SKILL.md) | Justify analytic exchanges, domain changes and remainder terms. |
| [prove-regularity-estimates](skills/prove-regularity-estimates/SKILL.md) | Prove a regularity estimate or audit continuation of a solution. |
| [analyze-orbits-and-recurrence](skills/analyze-orbits-and-recurrence/SKILL.md) | Determine which orbits, exceptional sets and return times a dynamical argument covers. |
| [prove-probabilistic-bounds](skills/prove-probabilistic-bounds/SKILL.md) | Prove probability inequalities under explicit dependence assumptions. |

#### Logic and foundations

| Skill | When to use it |
|---|---|
| [analyze-definability](skills/analyze-definability/SKILL.md) | Check definability and transfer in a fixed language and model class. |
| [verify-relative-consistency](skills/verify-relative-consistency/SKILL.md) | Check a relative consistency or independence argument in its stated metatheory. |
| [prove-decidability-reductions](skills/prove-decidability-reductions/SKILL.md) | Verify an effective decision procedure or undecidability reduction. |

### Theoretical computer science

Start with the [computer science guide](skills/engineering-mode/references/computer-science.md). It covers ten specialist decisions and six worked extensions on reduction chains, finite cutoffs, geometric construction cost, effective arithmetic, normalization and quantum computation.

From the source checkout, try a question and resume an investigation. The saved example rules out one approach to a reset-word bound. The remaining job is to construct a potential. The general conjecture remains unresolved in the example.

```sh
python3 -IB skills/engineering-mode/scripts/route.py plan --query "Does a proof of P ≠ NP relativize?"
sample=skills/analyze-automata-and-words/examples
python3 -IB skills/plan-proof-reductions/scripts/plan.py "$sample/reset.json" --records "$sample/reviewed.json"
```

#### Models and algorithm analysis

| Skill | When to use it |
|---|---|
| [verify-model-simulations](skills/verify-model-simulations/SKILL.md) | Transfer an algorithm to another machine and prove its overhead. |
| [derive-amortized-bounds](skills/derive-amortized-bounds/SKILL.md) | Account for a sequence of operations, restarts and comparator costs. |
| [verify-algebraic-algorithms](skills/verify-algebraic-algorithms/SKILL.md) | Turn a finite identity or degeneration into a recursive cost bound. |

#### Structure and explicit constructions

| Skill | When to use it |
|---|---|
| [analyze-automata-and-words](skills/analyze-automata-and-words/SKILL.md) | Prove a word, state or synchronization bound. |
| [derive-graph-decompositions](skills/derive-graph-decompositions/SKILL.md) | Find or exclude a structural witness and reconstruct a solution. |
| [construct-derandomizations](skills/construct-derandomizations/SKILL.md) | Build and charge for deterministic hitting sets or generators. |

#### Lower bounds and reductions

| Skill | When to use it |
|---|---|
| [audit-proof-barriers](skills/audit-proof-barriers/SKILL.md) | Check whether a limitation theorem applies to a proof method. |
| [prove-circuit-lower-bounds](skills/prove-circuit-lower-bounds/SKILL.md) | Establish a bound for every competitor in the stated gate class. |
| [prove-communication-bounds](skills/prove-communication-bounds/SKILL.md) | Bound the communication needed to compute on separate inputs. |
| [verify-cryptographic-reductions](skills/verify-cryptographic-reductions/SKILL.md) | Check theoretical implications between security games and track success loss. |

### Physics research

Start with the [physics guide](skills/engineering-mode/references/physics.md) for a single decision or a shared research question. Reproduce the survey and kinetic examples, check a [semidefinite bound](skills/certify-optimization/references/semidefinite.md) or test a [physical duality](skills/compare-algebraic-structures/references/physical-duality.md). The planner can assign a guide for a confirmed fact and order the other requested checks.

#### Measurement and sampling

| Skill | Use it to |
|---|---|
| [validate-observation-models](skills/validate-observation-models/SKILL.md) | Predict recorded counts or likelihoods under exposure, censoring and selection. |
| [bound-inverse-problems](skills/bound-inverse-problems/SKILL.md) | Bound a source property over all states compatible with noisy observations. |
| [test-measurement-consistency](skills/test-measurement-consistency/SKILL.md) | Compare measurements of the same estimand with shared errors and correlated nuisances. |
| [validate-ensemble-sampling](skills/validate-ensemble-sampling/SKILL.md) | Test whether finite sampling represents the target equilibrium ensemble across sectors. |
| [validate-rare-event-rates](skills/validate-rare-event-rates/SKILL.md) | Recover a physical transition rate or first passage law from biased path ensembles. |

#### Quantum operations and states

| Skill | Use it to |
|---|---|
| [verify-quantum-channels](skills/verify-quantum-channels/SKILL.md) | Test complete positivity and trace constraints with an entangled reference. |
| [analyze-open-quantum-dynamics](skills/analyze-open-quantum-dynamics/SKILL.md) | Check whether time-indexed channels support a proposed generator, memory law or divisibility claim. |
| [verify-quantum-error-correction](skills/verify-quantum-error-correction/SKILL.md) | Check recovery of logical states under a specified code, noise law and decoder. |
| [bound-many-body-truncation](skills/bound-many-body-truncation/SKILL.md) | Bound observable and energy errors from discarded many-body states. |

#### Symmetries and interactions

| Skill | Use it to |
|---|---|
| [verify-gauge-reductions](skills/verify-gauge-reductions/SKILL.md) | Check constraints, gauge fixing, residual actions and physical boundary charges. |
| [audit-quantum-symmetries](skills/audit-quantum-symmetries/SKILL.md) | Audit whether a classical symmetry survives quantization and supports the claimed selection rule. |
| [match-effective-theories](skills/match-effective-theories/SKILL.md) | Match effective theories in a common regime with a controlled expansion. |
| [analyze-scattering-amplitudes](skills/analyze-scattering-amplitudes/SKILL.md) | Distinguish threshold effects from resonance poles in scattering data. |

#### Nonlinear and transport equations

| Skill | Use it to |
|---|---|
| [prove-nonlinear-existence](skills/prove-nonlinear-existence/SKILL.md) | Prove that a nearby exact nonlinear solution exists from a computed approximation. |
| [validate-kinetic-closures](skills/validate-kinetic-closures/SKILL.md) | Test whether retained moments determine a kinetic flux in a stated regime. |
| [verify-conservative-discretizations](skills/verify-conservative-discretizations/SKILL.md) | Verify cell balances, interface fluxes and discrete constraints in a conservation scheme. |
| [validate-equations-of-state](skills/validate-equations-of-state/SKILL.md) | Check thermodynamic tables against one potential and the relevant stability conditions. |
| [verify-radiative-transfer](skills/verify-radiative-transfer/SKILL.md) | Verify transport from emissivity and opacity to emergent radiation. |

#### Spacetime

| Skill | Use it to |
|---|---|
| [verify-spacetime-extensions](skills/verify-spacetime-extensions/SKILL.md) | Check whether a spacetime admits an extension of the specified regularity. |
| [verify-relativistic-evolution](skills/verify-relativistic-evolution/SKILL.md) | Check relativistic initial data, constraint propagation and physical signal extraction. |

### Develop and test mathematical results

| Skill | Use it to |
|---|---|
| [develop-learning-theory](skills/develop-learning-theory/SKILL.md) | Prove what can be learned under a stated sampling model. |
| [validate-probabilistic-inference](skills/validate-probabilistic-inference/SKILL.md) | Check posterior computation, predictive uncertainty and decisions. |
| [apply-information-theory](skills/apply-information-theory/SKILL.md) | Derive information limits and construct codes under the same assumptions. |
| [prove-complexity-bounds](skills/prove-complexity-bounds/SKILL.md) | Prove upper and lower bounds and audit reductions. |
| [prove-uniform-bounds](skills/prove-uniform-bounds/SKILL.md) | Track powers, logarithms and constants to see whether an estimate survives refinement. |
| [analyze-quantum-spectra](skills/analyze-quantum-spectra/SKILL.md) | Separate a Hamiltonian’s low energies from the weight a particular probe places there. |
| [calibrate-lattice-models](skills/calibrate-lattice-models/SKILL.md) | Trace a common calibration through lattice refinements and bound error amplification. |
| [audit-fermion-algebra](skills/audit-fermion-algebra/SKILL.md) | Verify occupation signs, charge sectors and operator identities before projecting. |
| [check-field-reconstruction](skills/check-field-reconstruction/SKILL.md) | Find negative reflected norms and track the assumptions for locality and a common cone. |
| [identify-quantum-subsystems](skills/identify-quantum-subsystems/SKILL.md) | Test whether two observable algebras define independent quantum tensor factors. |
| [control-renormalization-flows](skills/control-renormalization-flows/SKILL.md) | Check invariant domains, fixed point attraction and accumulated error under repeated renormalization. |
| [establish-continuum-limits](skills/establish-continuum-limits/SKILL.md) | Turn all-scale estimates into convergence bounds and test agreement of different refinements. |
| [test-emergent-geometry](skills/test-emergent-geometry/SKILL.md) | Determine which distances are forced by a partial set of pair measurements. |
| [discover-conjectures](skills/discover-conjectures/SKILL.md) | Search for conjectures and challenge them on separate examples. |

**Check two common gaps in a proof.** The first example tracks a ratio whose denominator vanishes. Its upper estimate loses four powers of the spacing. The second has a low excited mode with zero weight in the chosen probe. Run both from the repository root with Python 3.10 or newer.

```sh
python3 -IB skills/prove-uniform-bounds/scripts/bounds.py skills/prove-uniform-bounds/examples/example.json
python3 -IB skills/analyze-quantum-spectra/scripts/spectrum.py skills/analyze-quantum-spectra/examples/example.json
```

Both commands accept `-` for JSON on standard input. Read the conclusion in the returned JSON. A successful calculation can leave the proposed bound open. For a [worked example across scales](skills/engineering-mode/references/spectral-weight.md), compare a sequence of probes with the same spectral gap and different low-energy weight.

**Follow a particle across one dynamical link.** The [six-tool example](skills/engineering-mode/references/lattice-checks.md) checks fermion signs and Gauss constraints, tests a proposed subsystem split, computes spectral weight and follows that weight into a calibration, a reflected norm and a conditional bound. The fixed two-site model isolates each assumption.

```sh
python3 -IB skills/calibrate-lattice-models/scripts/one_link.py
```

**Which distances survive refinement?** In [three quantum states](skills/engineering-mode/references/physics-limits.md), two measured distances agree at every step. A third separates two possible limits. Replay the exact calculation and inspect the Lean proofs of the bounds.

```sh
python3 -IB skills/establish-continuum-limits/scripts/three_states.py
```

Try the [conjecture search](skills/discover-conjectures/references/search.md) from the repository root. Two rules fit six examples. A separate case breaks one, and a Lean proof establishes an equivalence for the other across all natural numbers.

```sh
cd skills/discover-conjectures
python3 -IB scripts/discover.py mine examples/development.json
python3 -IB scripts/discover.py challenge examples/development.json examples/challenge.json
```

### Formalize a physical theory

For a claim about a Hamiltonian, first specify its domain and which states an experiment can prepare. Compare the statement with the resulting theorem and trace the assumptions used by the proof. A valid statement about each finite cutoff can still lack a single bound that works at all cutoffs.

| Skill | When to use it |
| --- | --- |
| [formalize-mathematical-physics](skills/formalize-mathematical-physics/SKILL.md) | Translate a preparation, evolution and readout into a typed model with units and a realizable example. |
| [audit-physical-assumptions](skills/audit-physical-assumptions/SKILL.md) | Separate postulates and fitted inputs from predictions with independent measurements. |
| [verify-operator-theory](skills/verify-operator-theory/SKILL.md) | Check domains, adjoints, forms and the operator used for spectral calculus. |
| [verify-stochastic-analysis](skills/verify-stochastic-analysis/SKILL.md) | Check densities, null sets, conditional laws, stopping and integrability. |
| [verify-theorem-correspondence](skills/verify-theorem-correspondence/SKILL.md) | Compare the checked theorem with the original claim, including quantifier order and limits. |
| [audit-proof-dependencies](skills/audit-proof-dependencies/SKILL.md) | Trace compiled proof dependencies and distinguish logical axioms from local premises. |
| [integrate-formal-theories](skills/integrate-formal-theories/SKILL.md) | Join proofs on one model and test for incompatible assumptions. |

For example, if a proof uses both an unbounded generator and a path law, confirm those facts and check how the two representations are joined.

```sh
python3 -IB skills/engineering-mode/scripts/route.py plan \
  --fact physics-model --fact operator-domain --fact path-law \
  --fact scientific-statement --fact dependency-closure --fact joint-theory
```

The planner selects guides. A theorem still needs a replay in the chosen proof assistant and a separate check of its physical interpretation.

### Verify a scientific result

Give the reviewer the original question and the worker's evidence separately. Each guide below includes a specific executable check. The [verification guide](skills/engineering-mode/references/science.md) explains the supported domains, how to combine checks and what still needs independent review.

| Skill | Decision |
|---|---|
| [formalize-mathematics](skills/formalize-mathematics/SKILL.md) | Check a formal proof or a countermodel against frozen hypotheses and a conclusion. |
| [solve-constraints](skills/solve-constraints/SKILL.md) | Find a feasible assignment or replay an impossibility proof for a precise encoding. |
| [certify-optimization](skills/certify-optimization/SKILL.md) | Certify an optimum, infeasibility or unboundedness under the original constraints. |
| [certify-numerical-computation](skills/certify-numerical-computation/SKILL.md) | Bound a numerical result across a continuous domain, including approximation and rounding errors. |
| [perform-symbolic-computation](skills/perform-symbolic-computation/SKILL.md) | Establish an exact algebraic identity or elimination with explicit domain restrictions. |
| [control-statistical-error](skills/control-statistical-error/SKILL.md) | Control false positives over a family of tests and repeated looks. |
| [verify-exhaustive-search](skills/verify-exhaustive-search/SKILL.md) | Verify coverage, pruning and exact counts in a finite or distributed search. |
| [analyze-dynamical-systems](skills/analyze-dynamical-systems/SKILL.md) | Establish stability, invariance or failure under repeated or continuous dynamics. |
| [verify-differential-equations](skills/verify-differential-equations/SKILL.md) | Verify a proposed ODE or PDE solution against its equation, data and error tolerance. |
| [verify-computational-models](skills/verify-computational-models/SKILL.md) | Establish reachability and quantitative guarantees for a specified computational model. |

**Can an optimum be fractional?** On a triangle, select as many mutually nonadjacent vertices as possible. Replay a feasible selection, a resolution proof, a separate recount and a dual certificate for the continuous relaxation. Run from the repository root with Python 3.10 or newer.

```sh
python3 -IB skills/engineering-mode/scripts/science.py bundle \
  skills/engineering-mode/examples/triangle.json skills/engineering-mode/examples/witnesses.json
```

The integer optimum is one. The relaxation reaches 3/2. Check the [translation from graph to constraints](skills/engineering-mode/references/science.md#one-graph-two-optima) before transferring the result.

### Study feedback and regulation

| Skill | Question |
|---|---|
| [identify-system-dynamics](skills/identify-system-dynamics/SKILL.md) | What dynamics can the measurements distinguish? |
| [verify-regulation](skills/verify-regulation/SKILL.md) | Can any policy succeed with these signals and actions? |
| [design-feedback-control](skills/design-feedback-control/SKILL.md) | Which feedback produces the requested dynamics? |
| [verify-robust-control](skills/verify-robust-control/SKILL.md) | Can a fixed controller keep its promises under uncertainty? |

**Can a stable controller exceed its limits?** Replay [four checks on one system](skills/engineering-mode/references/cybernetics.md) from the repository root. The nominal error halves each tick. With the permitted uncertainty, the worst next magnitude is 15/8 against a limit of 2. Reduce the command bound to 2 in a copy. The signal can demand 17/8 even though the nominal dynamics still decay.

```sh
python3 -IB skills/engineering-mode/scripts/science.py loop \
  skills/engineering-mode/examples/loop.json skills/engineering-mode/examples/replay.json
```

### Study interacting systems

| Skill | Question |
|---|---|
| [model-agent-interactions](skills/model-agent-interactions/SKILL.md) | Could the local rules and schedule produce this history? |
| [analyze-interaction-networks](skills/analyze-interaction-networks/SKILL.md) | Which signals could reach a participant in time? |
| [verify-coarse-graining](skills/verify-coarse-graining/SKILL.md) | Can a smaller model preserve the effects of each action? |
| [analyze-collective-dynamics](skills/analyze-collective-dynamics/SKILL.md) | How likely is the population to reach and maintain agreement? |

[Replay the four-agent study](skills/engineering-mode/references/interactions.md) from the repository root. Two groups with the same vote count reach consensus within two updates with probabilities of 1/8 and 1/4. The checker finds the lost distinction, builds a six-state model and rechecks both predictions on it. The guide shows where the same summary fails on a larger ring.

```sh
python3 -IB skills/engineering-mode/scripts/science.py network \
  skills/engineering-mode/examples/network.json skills/engineering-mode/examples/observations.json
```

### Investigate interconnection and resilience

| Skill | Question |
|---|---|
| [compose-dynamical-systems](skills/compose-dynamical-systems/SKILL.md) | Do connected components define unique signals and account for every stock? |
| [analyze-stochastic-dynamics](skills/analyze-stochastic-dynamics/SKILL.md) | Which states recur and what happens in the long run under a fixed random law? |
| [trace-cascades](skills/trace-cascades/SKILL.md) | Which failures spread beyond the initial shock? |
| [verify-system-viability](skills/verify-system-viability/SKILL.md) | From which states can a controller keep the system safe indefinitely? |

[Replay the delayed review queue](skills/engineering-mode/references/resilience.md) from the repository root. At two new tasks per tick the waiting queue clears at least once with probability 99/100. It eventually overflows with probability one. Admitting one task per tick keeps this queue within its limit for every allowed shock sequence.

```sh
python3 -IB skills/engineering-mode/scripts/science.py resilience \
  skills/engineering-mode/examples/resilience.json skills/engineering-mode/examples/recompute.json
```

### Investigate adaptation and incentives

| Skill | Question |
|---|---|
| [study-adaptive-systems](skills/study-adaptive-systems/SKILL.md) | Can the learning rule itself generate this change of policy or topology? |
| [study-evolutionary-dynamics](skills/study-evolutionary-dynamics/SKILL.md) | Did the population change through replacement or within lineages? |
| [analyze-strategic-interactions](skills/analyze-strategic-interactions/SKILL.md) | Could a participant profit by deviating alone? |
| [study-observer-effects](skills/study-observer-effects/SKILL.md) | Does measuring or publishing a score change future behavior or sampling? |

[Replay a two-person evaluation](skills/engineering-mode/references/adaptation.md) from the repository root. Neither participant can gain by changing alone. Publishing the rubric produces a cycle in which the score rises from 2 to 8 on one step while the independent mean drops from 5 to 1.

```sh
python3 -IB skills/engineering-mode/scripts/science.py adaptation \
  skills/engineering-mode/examples/adaptation.json skills/engineering-mode/examples/outcomes.json
```

### Investigate organization across scales

| Skill | Question |
|---|---|
| [measure-predictive-complexity](skills/measure-predictive-complexity/SKILL.md) | Which histories predict different futures? |
| [test-emergent-mechanisms](skills/test-emergent-mechanisms/SKILL.md) | Which interaction can explain an emergent pattern? |
| [test-critical-phenomena](skills/test-critical-phenomena/SKILL.md) | Does a sharp threshold persist across sizes and sweep protocols? |
| [analyze-nonequilibrium-systems](skills/analyze-nonequilibrium-systems/SKILL.md) | Does a stationary system carry hidden currents? |

[Replay a three-site ring](skills/engineering-mode/references/organization.md) from the repository root. A binary sensor distinguishes two next-step forecasts while hiding a steady clockwise current. Giving the third site its own label reveals the current without changing the dynamics.

```sh
python3 -IB skills/engineering-mode/scripts/science.py organization \
  skills/engineering-mode/examples/organization.json skills/engineering-mode/examples/sweeps.json
```

### Check low-level behavior

| Skill | Use it to |
|---|---|
| [reconcile-data](skills/reconcile-data/SKILL.md) | Reconcile expected source units with actual delivery, including retries, omissions and conflicting records. |
| [verify-incremental-computation](skills/verify-incremental-computation/SKILL.md) | Compare cached or replayed results with clean computation at each promised cutoff. |
| [verify-memory-safety](skills/verify-memory-safety/SKILL.md) | Trace ownership, bounds and reclamation across unsafe calls, borrowed buffers and cancellation. |
| [verify-atomics](skills/verify-atomics/SKILL.md) | Check atomic publication and visibility against the language memory model. |
| [verify-failure-atomicity](skills/verify-failure-atomicity/SKILL.md) | Check durable outcomes when writes or recovery stop partway through. |
| [enforce-authority](skills/enforce-authority/SKILL.md) | Limit who can act on which resource and when that permission must still hold. |
| [protect-data-flow](skills/protect-data-flow/SKILL.md) | Check what private values can change across public and authorized channels. |
| [design-algorithms](skills/design-algorithms/SKILL.md) | Choose an algorithm and establish what it may discard, how much work it does and why. |
| [verify-numerics](skills/verify-numerics/SKILL.md) | Check machine arithmetic, approximation error and threshold decisions. |
| [optimize-kernels](skills/optimize-kernels/SKILL.md) | Optimize hot paths, layout, vector tails and device transfers with a correct fallback. |

### Draw, render and interact with a model

| Skill | Use it to |
|---|---|
| [draft-engineering-drawings](skills/draft-engineering-drawings/SKILL.md) | Reconcile dimension sources, draft coordinated views and check the exported sheet against known measurements. |
| [render-3d-scenes](skills/render-3d-scenes/SKILL.md) | Build a readable 3D scene and check scale, orientation, lighting, visibility and selection in the rendered view. |
| [design-responsive-interactions](skills/design-responsive-interactions/SKILL.md) | Keep live feedback accurate and controls reachable through gestures, delayed results and viewport changes. |

### Choose and delegate work

| Skill | Use it to |
|---|---|
| [qualify-agent-workflows](skills/qualify-agent-workflows/SKILL.md) | Compare changes to instructions or routing on matched tasks and determine how much supervision a workflow needs. |
| [allocate-work](skills/allocate-work/SKILL.md) | Choose feasible outcomes across initiatives under constraints on review, compute, deadlines and builder attention. |
| [partition-failures](skills/partition-failures/SKILL.md) | Split a shared failure into independently reproducible assignments while preserving component interactions. |
| [isolate-workspaces](skills/isolate-workspaces/SKILL.md) | Provide independent services, state and side-effect destinations for workers, including reset and expiry. |

### Build and integrate

| Skill | Use it to |
|---|---|
| [plan-delivery](skills/plan-delivery/SKILL.md) | Break work into independently checkable units and expose dependencies. |
| [coordinate-workers](skills/coordinate-workers/SKILL.md) | Allocate ownership, verify integrated changes, and measure how many workers the queue can sustain. |
| [design-retries](skills/design-retries/SKILL.md) | Handle duplicate requests and lost acknowledgments across external effects. |
| [design-concurrency](skills/design-concurrency/SKILL.md) | Protect a genuinely shared invariant under conflicting operations. |
| [assess-impact](skills/assess-impact/SKILL.md) | Trace compatibility across clients, stored data, deployment, and rollback. |
| [migrate-interface](skills/migrate-interface/SKILL.md) | Move consumers safely and establish when the legacy path can be retired. |
| [automate-change](skills/automate-change/SKILL.md) | Turn a mechanical sweep into a previewable, repeatable, resumable operation. |
| [enforce-lint-rules](skills/enforce-lint-rules/SKILL.md) | Run applicable checks while editing and turn repeated source guidance into a precise lint diagnostic with a repair and recheck command. |
| [comment-code](skills/comment-code/SKILL.md) | Deprecated name kept for old workflows. Follow `enforce-lint-rules` for current source guidance. |

### Carry a guarantee from design into production

| Skill | Use it to |
|---|---|
| [map-guarantees](skills/map-guarantees/SKILL.md) | Find every route that can affect a promised behavior and record its evidence or open obligations. |
| [compose-guarantees](skills/compose-guarantees/SKILL.md) | Check that local contracts jointly establish a shared promise, including resource budgets and progress during upgrades. |
| [design-verified-core](skills/design-verified-core/SKILL.md) | Isolate a critical decision so its implementation can be verified and its assumptions identified. |
| [certify-results](skills/certify-results/SKILL.md) | Design a small checker for a witness supplied by a solver, optimizer, or other result producer. |
| [verify-protocol](skills/verify-protocol/SKILL.md) | Check what can go wrong across retries, crashes, and conflicting operations, and what progress requires. |
| [check-refinement](skills/check-refinement/SKILL.md) | Determine whether a replacement preserves the contract that other components rely on. |
| [gate-integration](skills/gate-integration/SKILL.md) | Require interpretable results for all expected checks on the actual combined candidate. |
| [qualify-release](skills/qualify-release/SKILL.md) | Establish which claims apply to the packaged artifact and the configuration about to run. |
| [monitor-assumptions](skills/monitor-assumptions/SKILL.md) | Detect changes to a proof's operating assumptions and identify which decisions are affected. |

### Operate a production service

| Skill | Use it to |
|---|---|
| [map-service-capacity](skills/map-service-capacity/SKILL.md) | Establish the supported traffic and resource envelope for each workload mix, including a burst or a lost worker. |
| [evaluate-canary](skills/evaluate-canary/SKILL.md) | Decide whether exposure should advance, hold, or recover using an identified candidate, a control and user objectives. |
| [rehearse-recovery](skills/rehearse-recovery/SKILL.md) | Measure service restoration and data loss in an isolated drill, including acknowledged records and side effects. |

### Build with System One models

Start with one input and follow the model output to its consumer. Keep authority, exact calculations and writes in application code. A complete TypeSafe Jev decision service uses all seven guides. A System One encoder feeding search needs evidence, workflow and signal checks, even when it never answers a question. The [Jev documentation review](docs/jev-documentation-review.md) links to the underlying design guidance.

Every path through this family requires [verify-contracts](skills/verify-contracts/SKILL.md). The [contract examples](skills/build-with-system-one/references/contracts.md) show how to reject stale, missing or mismatched readings, bind evidence to the implementation and enroll checks in a project. [Formal examples](skills/build-with-system-one/references/proofs.md) separate proven invariants, bounded schedules and tests from measured model quality.

| Skill | Use it to |
|---|---|
| [build-with-system-one](skills/build-with-system-one/SKILL.md) | Identify the actual capabilities, consumer, applicable guides and checks for every use. |
| [prepare-system-one-evidence](skills/prepare-system-one-evidence/SKILL.md) | Trace input provenance, permissions, cutoffs and candidate coverage. |
| [design-system-one-questions](skills/design-system-one-questions/SKILL.md) | Select Noul, Choice, Score, or experimental Box and give each question the evidence it needs. |
| [integrate-jev-api](skills/integrate-jev-api/SKILL.md) | Implement the native, Python, or JavaScript adapter and distinguish valid readings from failures. |
| [compose-system-one-workflows](skills/compose-system-one-workflows/SKILL.md) | Batch independent judgments, stage dependent ones, and turn uncertain readings into explicit policy outcomes. |
| [validate-system-one-signals](skills/validate-system-one-signals/SKILL.md) | Check the meaning and quality of probabilities, locations, rankings, features or streams. |
| [evaluate-system-one-decisions](skills/evaluate-system-one-decisions/SKILL.md) | Compare outcomes on held-out cases, measure wrong actions and review burden, and decide whether a change merits promotion. |

### Build assessments, benchmarks, and simulations

Use these when a product grades a response, samples cases for an assessment or benchmark, or simulates an external procedure. For a benchmark, first establish that each case can be scored fairly. Then check which cases the release actually exercised.

| Skill | Use it to |
|---|---|
| [validate-assessment-items](skills/validate-assessment-items/SKILL.md) | Independently solve a learner- or model-facing item, challenge its key or rubric, and bind the review to the revision that will be graded. |
| [summit-training-data-test-questions](skills/summit-training-data-test-questions/SKILL.md) | Create and verify independent biology and medicine training tasks for AI labs. Package expert reasoning questions, keys, solutions, rubrics and sources as v1 ZIPs. Apply Summit rules only to actual Summit work. |
| [audit-assessment-blueprints](skills/audit-assessment-blueprints/SKILL.md) | Compare intended coverage with the eligible bank and the assessment forms or benchmark cases actually delivered. |
| [test-simulation-fidelity](skills/test-simulation-fidelity/SKILL.md) | Replay reference scenarios and find where the simulator's observable behavior diverges from the procedure it represents. |

### Verify and review

| Skill | Use it to |
|---|---|
| [verify-journey](skills/verify-journey/SKILL.md) | Run a real product journey and read back its observable effects. |
| [test-stateful-features](skills/test-stateful-features/SKILL.md) | Generate and replay sequences against a running product and check independent, user-visible properties. |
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
| [prevent-recurrence](skills/prevent-recurrence/SKILL.md) | Find recurring causes in a bounded review and test safeguards against genuine mistakes and allowed cases. |
| [recover-disk-space](skills/recover-disk-space/SKILL.md) | Respond to a low-space warning, identify recent growth in builds and downloads, and automatically reclaim finished artifacts released by their owners. |
| [record-decisions](skills/record-decisions/SKILL.md) | Preserve consequential choices, supporting evidence, and corrections across workers. |
| [verify-developer-docs](skills/verify-developer-docs/SKILL.md) | Run first-use and recovery guides against the documented release. |
| [founder-brief](skills/founder-brief/SKILL.md) | Turn updates from selected workstreams into a concise set of founder decisions. |

## Acknowledgments

NyeStack draws inspiration from Lauren Tan’s pstack. Her work on verifiable engineering, independent review, and agent coordination informed this collection. The [original design reference](https://github.com/cursor/plugins/tree/6c011afe77bfca5e31f6b007b85547565a9a4105/pstack) and [pstack 0.15.51](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/pstack) informed the workflow examples, including bounded tuning and comparisons of instruction changes.
