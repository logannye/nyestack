# Foundational mathematics across disciplines

Can a safety argument about a program help rule out a state in a signaling model? Both ask about reachability. If a map sends every initial state and every allowed transition into another system, an invariant of that system pulls back to the first. An extra simultaneous update can break the map. A reachable abstract state can also be spurious.

Start with the [operating guide](../skills/engineering-mode/references/science-foundations.md). It gives search, replay, handoff and history commands for a checkout or an installed provider. The [research handoff](../ROADMAP.md#one-research-handoff) applies to each use.

## Where the mathematics lives

The [question collection](../skills/engineering-mode/references/research-questions.json) preserves 97 mathematical, 98 physical, 83 computing and 42 biological questions. Forty anchors test the first twelve groups below. An anchor identifies a question worth attempting, regardless of its current proof status. The groups overlap through shared operations and obligations. They complement the [discovery landscape](discovery-landscape.md) and the original [proof catalog](../skills/engineering-mode/references/foundations.md).

| Question family | Anchors | Inference to challenge |
| --- | --- | --- |
| Logic, order and semantics | M02 M07 M30 | A rule with a captured variable or an absent freshness premise must fail. |
| Algebra and linear structure | M09 M10 M16 | A map that depends on the chosen representative cannot descend to a quotient. |
| Arithmetic and discrete structures | M24 M29 M33 | A many-to-one encoding must fail a count-preservation claim. |
| Geometry and topology | M38 M42 M43 | A coordinate formula that fails on a chart overlap cannot define a global quantity. |
| Analysis, integration and operators | M47 M48 M52 | Pointwise convergence alone must not permit exchanging a limit and an integral. |
| Probability, statistics and information | M62 M63 M68 B16 | Equal marginals do not license independent sampling. A stationary distribution does not certify mixing. |
| Dynamics, stability and control | M57 M84 P01 B83 | An asymptotic limit equal to a threshold need never reach it in finite time. |
| Balance laws, fields and thermodynamics | M96 P05 P09 P17 | An open boundary changes the balance. Internal cancellation alone cannot prove a closed-system identity. |
| Optimization and variation | M56 M81 M82 | A stationary saddle cannot count as a minimum. A free endpoint may add a boundary term. |
| Computation, algorithms and refinement | C02 C11 C20 C22 | Matching final states can hide a wrong trace, a dropped duplicate or divergent behavior. |
| Numerical and symbolic computation | M73 M74 C91 | An identity over exact reals cannot license a reassociation of floating-point sums. |
| Quantum states and symmetries | M90 P25 P28 | Trace preservation alone cannot establish positivity, complete positivity or a physical channel. |

Use `proof_library.py explore --question ID` to inspect the statement and limitations for each ID. The source, ordered signatures and proof edges live with the methods. The question record holds references and domain obligations. Some subjects only have a guide or an open obligation. A question-specific theorem never qualifies a whole discipline.

## What changes when one field helps another

**C22 and B21.** [The core transfer](../examples/verification/foundations/Transfer.lean) instantiates [a single simulation theorem](../skills/engineering-mode/references/InvariantTransfer.lean). The counter projection discards time. The signal model has a fixed Boolean update semantics. Its conclusions are mathematical facts about that model. The [receiving test](../tests/check_science_use.py) uses its own endpoint and a typed application. At each change it matches anonymous supplier proposals against the actual outstanding premises and checks the selected proof against project history. It retires a use, selects a different proof, drops the last support and later restores the route with a new version. A replacement premise cannot silently change an existing derivation. A signed negative answer, authorization mismatch and withdrawal are separate events. A restart preserves history and requires a new request.

**M48 and M56.** The existing [finite energy calculation](../skills/engineering-mode/references/TentEnergy.lean) leaves open the correspondence with an integral. The [real-valued tent](../skills/engineering-mode/references/advanced-affinetent.md) proves the weak derivative and exact integral identities and applies the original declaration. At inverse width `m²` and inverse height `m` the energy stays at two. A direct proof is separate. The [interval argument](../skills/engineering-mode/references/advanced-weakpatch.md) shows how to combine signed segments. The [search exercise](../tests/check_science_frontier.py) removes names from worker proposals and keeps the ordered side conditions. The examples and pairings are disclosed. A researcher can repeat the transfer without treating it as a blind discovery trial.

**M96, B01 and B85.** One column identity can conserve several observables, provided that each weight annihilates every internal column. The [finite law](../skills/engineering-mode/references/ColumnBalance.lean) exposes any boundary contribution. For P05, the [continuum client](../skills/engineering-mode/references/advanced-continuum.md) needs a differentiable motion, a transported density and a localization argument. A conserved amount over one region cannot identify a pointwise residual.

## What to check before using a result

| Failure mode | Observable test and owner |
| --- | --- |
| An indexed question is mistaken for a proof | [Discovery](../tests/test_foundations.py) keeps the question open even when its definition and a proposed route are present. |
| Existence is offered for an executable request | Bind the requested observation to the program. The [core tests](../tests/check_science.py) run the sequent decision procedure against separately computed valuations. |
| Premises use different witnesses | The [handoff tests](../tests/test_foundations.py) vary the binder, order and repeated variable while keeping the scalar type. |
| A bounded result replaces a universal statement | Change the horizon in the method profile. An application with the old assumptions cannot clear it. |
| A chosen dependency is withdrawn | The [frontier replay](../tests/check_science_frontier.py) retains the independent route, tests loss of both and exercises restoration. |
| A cycle supplies its own evidence | Reject unsupported earlier references. Recompute support from independently checked roots. |
| Multiplicity disappears in a quotient | Compare the [subset construction](../skills/engineering-mode/references/PowersetMachine.lean) with the requested path count. |
| The consumer loses authority | A [retired use](../tests/check_science_use.py) becomes unavailable while its original Lean proof remains checkable. |
| A lookup table reproduces training cases | Keep the bindings and adapters, flag a repeated probe and require a new consequence. Use [isolated removal controls](../tests/check_engine_study.py). |

When a new result arrives, ask which independent projects have the same missing premise. Reconstruct the exact constraints and compare the strongest direct alternative. Track the number of checked applications still usable, the work per use, failed cases and the verification backlog. Report unmeasured costs as unknown. The [comparison instrument](../skills/engineering-mode/references/engine-study.md) exercises disclosed examples. Claims of novelty, empirical adequacy, autonomy and sustained compounding each require separate evidence.

## When to add a skill

Use aliases for vocabulary, a checked adapter for changed representations and a law with a real application and a challenge for new mathematics. Extend an existing checker when a new boundary can be tested mechanically. The [metatheory](../skills/formalize-mathematics/SKILL.md) and [variation](../skills/justify-analytic-transforms/SKILL.md) procedures live inside existing decisions. Consider a split only after a recurring failure on independently specified work, a distinct output and a comparison showing the parent misses the error without a gain on neighboring tasks.

For a rollout, compare the selected package on each host to an approved provider. Exercise the [provider check](../tests/check_foundation_provider.py) including the missing-reader case, then the project test against that exact location. Preserve custom files and the previous installation. A candidate checkout, staged layout and live native session are separate observations. Follow [protected verification](required-skills.md) before changing a controller or release. The roadmap keeps federation on hold.
