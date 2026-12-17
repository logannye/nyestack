# Work on one mathematical question

Start with the next disputed inference. For one well-defined decision, read the corresponding guide and use its example to understand the check. Ordinary coding work needs no mathematics workflow. A single agent can do the entire investigation in one workspace. A handoff is useful whenever another attempt, reviewer or future session needs to reproduce the result.

## Choose a starting point

For [theoretical computer science](computer-science.md), identify the machine, accessible information and resource budget before translating a result. The worked example tests two proposed proofs of a reset-word bound.

- **An open problem from a list.** Identify a dated primary formulation, equivalent versions and the exact residual cases. Verify claimed solutions against the original quantifiers and any corrections. Leave unverified cases unassessed. Use [prior art](../../map-prior-art/SKILL.md) separately for priority and novelty.
- **A pattern without a statement.** Start with [conjecture discovery](../../discover-conjectures/SKILL.md). Once a target is fixed, look for an auxiliary lemma at the first failed inference. For the Fibonacci update, two samples narrow the candidates. Expanding the polynomial identity proves why one candidate works on every pair.
- **A finished proof.** Use [proof interpretation](../../explain-proofs/SKILL.md) to trace the decisive inference. Test which feature of a construction matters by trying a nearby example where a stronger reading fails.
- **A proposed proof.** Use [theory development](../../develop-mathematical-theory/SKILL.md) to check its implications. Try boundary cases, conflicting witnesses and the converse. Pin the declaration before formal search. For a computed answer, prove the bridge back to the source claim.
- **A project with several routes.** Draw the smallest sufficient sets of premises. The [Ramsey walkthrough](../../plan-proof-reductions/references/plan.md) reuses a five-cycle witness across two potential upper bounds. Choose one leaf locally or partition the same immutable snapshot among workers. Keep the final implication as a separate obligation.

For mixed work run the planner from the skills directory. Add a fact only when its question is settled. For example, a fixed declaration needing proof search also requires replay.

```sh
python3 -IB engineering-mode/scripts/route.py plan --query "Find a proof of this fixed declaration" --fact proof-search
```

## What travels with a result

Use the existing project tracker or a short note. Record the exact statement and version, domain and quantifiers, assumptions, source locations, evidence and its digest, the attempted route, the strongest supported conclusion, and the next unresolved step. Distinguish a reported result, experiment, counterexample, conditional argument and replayed theorem. Preserve a failed approach with its smallest failure. A counterexample to a stronger lemma can leave the main conjecture intact.

1. Compare the [formal statement](../../verify-theorem-correspondence/SKILL.md) against a separately written target. Include definitions, type coercions and exceptional cases. Check a near miss such as repeated triangle vertices.
2. [Replay](../../formalize-mathematics/SKILL.md) in a clean pinned environment and [audit dependencies](../../audit-proof-dependencies/SKILL.md), including transitive axioms. Inspect the actual conclusion. A finite computation requires either a sound bridge covering the claimed domain or a separate proof.
3. [Assemble](../../integrate-formal-theories/SKILL.md) the selected results with common witnesses, compatible hypotheses and the same definitions. Recheck the combined theorem. Reopen affected steps when inputs change. [Challenge](../../challenge-research/SKILL.md) the strongest claim independently before reporting it.

## Worked paths

| Starting question | What to try | Where the conclusion stops |
|---|---|---|
| Can a positive even denominator be handled uniformly? | Check the arithmetic reduction, substitute the three denominators, replay [Even.lean](../../prove-arithmetic-reductions/references/Even.lean). | The witnesses permit repetition. Odd denominators remain outside the theorem. |
| Can a reverse injection serve as a section? | Fix the map and the selector assumption, then replay [Section.lean](../../verify-relative-consistency/references/Section.lean) and its Boolean counterexample. | A supplied selector suffices. Independence would require a separate metatheoretic argument. |
| Does a five-cycle establish the exact threshold? | Verify the witness, prove the upper bound and assemble both in [Ramsey33.lean](../../lift-computational-certificates/references/Ramsey33.lean). | The proof covers all smaller orders and six vertices. Its independent upper argument leaves the enumeration software outside the proof. |
| Can two implications close a third? | Run the [bounded search](../../search-formal-proofs/SKILL.md) and submit the emitted term to the [existing checker](science.md). | Replay establishes the propositional derivation under the supplied premises. |

## Select by the missing step

The examples are small, inspectable exercises. Each guide gives its scope and the evidence needed for a real problem. Follow the relevant links as the argument changes.

### Mathematical research

| Guide | When to use it | Bring back |
|---|---|---|
| [resolve-problem-status](../../resolve-problem-status/SKILL.md) | Reconcile formulations, reported solutions and the exact remaining open cases. | Dated sources, implication directions, parameter coverage, disputes and the residual question. |
| [explain-proofs](../../explain-proofs/SKILL.md) | Explain why an existing proof works and what its key ideas reveal. | Cited passages, decisive inference, a weakened step that fails, and limits of the interpretation. |
| [plan-proof-reductions](../../plan-proof-reductions/SKILL.md) | Show which sets of intermediate lemmas suffice to prove a target. | Conditional argument, alternative routes, shared leaves and remaining obligations. |
| [map-formal-prerequisites](../../map-formal-prerequisites/SKILL.md) | Locate the first missing definition, import or adapter for a theorem. | Pinned import probe, elaborated types, conversions, side conditions and missing prerequisites. |
| [synthesize-auxiliary-lemmas](../../synthesize-auxiliary-lemmas/SKILL.md) | Invent an intermediate claim that repairs a blocked inference. | Conditional parent step, legal instances, separating counterexample and outstanding lemma. |
| [transfer-proof-methods](../../transfer-proof-methods/SKILL.md) | Transport a proof technique across domains and isolate its first obstruction. | Object dictionary, translated inference, separating example and necessary repair. |
| [search-formal-proofs](../../search-formal-proofs/SKILL.md) | Construct a replayable proof term for a fixed formal goal within a budget. | Pinned declaration and candidate proof or residual goals with attempts and resource limits. |
| [lift-computational-certificates](../../lift-computational-certificates/SKILL.md) | Prove that a computation certifies the original mathematical claim. | Encoding theorem in the required direction, checker assurance, certificate, replay and any trust gap. |

### Finite structures and games

| Guide | When to use it | Bring back |
|---|---|---|
| [justify-symmetry-reductions](../../justify-symmetry-reductions/SKILL.md) | Justify a symmetry quotient and recover labeled counts. | A group action, orbit coverage, stabilizers and reconstructed witnesses. |
| [prove-extremal-bounds](../../prove-extremal-bounds/SKILL.md) | Match a construction to a universal obstruction for a sharp extremal bound. | Feasible construction, opposing bound, integer rounding and remaining gap. |
| [analyze-minimal-counterexamples](../../analyze-minimal-counterexamples/SKILL.md) | Justify minimality and extend a reduced solution to the original object. | Well-founded order, preserved class and extension argument or failed move. |
| [certify-game-strategies](../../certify-game-strategies/SKILL.md) | Certify a strategy against every legal reply with the right information. | Observable histories, legal strategy, opponent coverage and draw or termination argument. |

### Number theory

| Guide | When to use it | Bring back |
|---|---|---|
| [prove-arithmetic-reductions](../../prove-arithmetic-reductions/SKILL.md) | Prove a divisibility, congruence or descent reduction on integers. | Exact reduction, all residue classes, nonunits and exceptional primes. |
| [analyze-local-global-obstructions](../../analyze-local-global-obstructions/SKILL.md) | Audit local obstructions and lifts to global rational or integral points. | Place inventory, compatible lifts, descent cover and missing global implication. |
| [bound-arithmetic-sums](../../bound-arithmetic-sums/SKILL.md) | Control main terms, cancellation and errors in arithmetic sums. | Summation ranges, main term, exceptional contributions and a uniform error bound. |
| [bound-diophantine-approximation](../../bound-diophantine-approximation/SKILL.md) | Test whether approximation quality yields irrationality or transcendence. | Height control, nonvanishing, independence and a separating asymptotic inequality. |
| [audit-sieve-arguments](../../audit-sieve-arguments/SKILL.md) | Decide what a sieve estimate implies about primes or surviving integers. | Sifted set, weights, distribution range, error and proof of the claimed prime conclusion or gap. |

### Algebra and geometry

| Guide | When to use it | Bring back |
|---|---|---|
| [compare-algebraic-structures](../../compare-algebraic-structures/SKILL.md) | Verify morphisms, presentations and equivalences of algebraic structures. | Well-defined maps, preserved laws, kernel or explicit inverse and a failed converse. |
| [decompose-representations](../../decompose-representations/SKILL.md) | Decompose an action into representations over the specified field. | Action, field, submodules, multiplicities, splitting evidence and residual extension. |
| [analyze-geometric-fibers](../../analyze-geometric-fibers/SKILL.md) | Check how a geometric property behaves under specialization. | Base and morphism, fiber calculation, exceptional locus and valid scope. |
| [trace-homological-arguments](../../trace-homological-arguments/SKILL.md) | Trace homology, differentials and unresolved extensions through a diagram. | Degrees, maps, exactness, convergence, filtrations and extension evidence. |
| [certify-geometric-realizations](../../certify-geometric-realizations/SKILL.md) | Certify simultaneous coordinates, distances and boundary constraints. | Realized witness, normalization, constraint inventory and certified margins. |
| [verify-topological-invariants](../../verify-topological-invariants/SKILL.md) | Prove invariance and determine what an invariant can distinguish. | Allowed moves, invariance proof, separating pair and limits of the converse. |

### Analysis and dynamics

| Guide | When to use it | Bring back |
|---|---|---|
| [justify-analytic-transforms](../../justify-analytic-transforms/SKILL.md) | Justify analytic exchanges, domain changes and remainder terms. | Domain, convergence mode, interchange theorem, singularities and boundary terms. |
| [prove-regularity-estimates](../../prove-regularity-estimates/SKILL.md) | Prove a regularity estimate or audit continuation of a solution. | Solution class, boundary conditions, norm estimates, compactness and continuation criterion. |
| [analyze-orbits-and-recurrence](../../analyze-orbits-and-recurrence/SKILL.md) | Determine which orbits, exceptional sets and return times a dynamical argument covers. | Invariant domain, return argument, exceptional trajectories and quantifier scope. |
| [prove-probabilistic-bounds](../../prove-probabilistic-bounds/SKILL.md) | Prove probability inequalities under explicit dependence assumptions. | Joint law, dependence, moment bounds, tail event and separating coupling. |

### Logic and foundations

| Guide | When to use it | Bring back |
|---|---|---|
| [analyze-definability](../../analyze-definability/SKILL.md) | Check definability and transfer in a fixed language and model class. | Signature, parameters, formula or indistinguishable pair and limits of transfer. |
| [verify-relative-consistency](../../verify-relative-consistency/SKILL.md) | Check a relative consistency or independence argument in its stated metatheory. | Object and background theories, transfer direction, preservation and assumptions for each side. |
| [prove-decidability-reductions](../../prove-decidability-reductions/SKILL.md) | Verify an effective decision procedure or undecidability reduction. | Total computable translation, both directions and the resulting decidability implication. |

For the connection to physical states, instruments and dynamics, use the [physics guide](physics.md). Keep formal equivalence, computational cost and experimental agreement as separate conclusions.
