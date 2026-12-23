# Formal examples by guide

The first 33 guides each contribute a checkable claim. The final guide tests a new use of the shared library. Names below omit the common `NyeStack.` prefix. [Replay the examples](README.md) before using a result.

Run `python3 -IB skills/engineering-mode/scripts/assurance.py show GUIDE` from the repository root for the exact type, source files, dependencies and axiom sets.

| Area | Guides |
|---|---|
| Question formation and reuse | [certify-results](#certify-results) · [integrate-formal-theories](#integrate-formal-theories) · [maintain-proofs](#maintain-proofs) · [map-formal-prerequisites](#map-formal-prerequisites) · [map-guarantees](#map-guarantees) · [verify-relative-consistency](#verify-relative-consistency) |
| Certificates and bounds | [certify-numerical-computation](#certify-numerical-computation) · [certify-optimization](#certify-optimization) · [lift-computational-certificates](#lift-computational-certificates) · [solve-constraints](#solve-constraints) · [verify-computational-models](#verify-computational-models) · [verify-exhaustive-search](#verify-exhaustive-search) · [verify-numerics](#verify-numerics) |
| Discovery and proof planning | [discover-conjectures](#discover-conjectures) · [search-formal-proofs](#search-formal-proofs) · [transfer-proof-methods](#transfer-proof-methods) |
| Evidence and research operations | [audit-data-exposure](#audit-data-exposure) · [evaluate-reasoning-agents](#evaluate-reasoning-agents) · [reconcile-data](#reconcile-data) |
| Observation and control | [bound-inverse-problems](#bound-inverse-problems) · [design-representations](#design-representations) · [verify-regulation](#verify-regulation) · [verify-differential-equations](#verify-differential-equations) |
| Authorization and information flow | [enforce-authority](#enforce-authority) · [protect-data-flow](#protect-data-flow) |
| Implementation checks | [design-interface](#design-interface) · [validate-boundaries](#validate-boundaries) · [verify-journey](#verify-journey) |
| State and concurrency | [design-retries](#design-retries) · [verify-failure-atomicity](#verify-failure-atomicity) · [verify-protocol](#verify-protocol) |
| Coordination and evaluation | [coordinate-workers](#coordinate-workers) · [qualify-agent-workflows](#qualify-agent-workflows) |
| Transfer trial | [analyze-strategic-interactions](#analyze-strategic-interactions) |

## Question formation and reuse

### certify-results

The checked witness connects the requested endpoints and stays within budget. The user must check the map independently. A cheaper route may exist.

| Use | Source |
|---|---|
| Decision | [certify-results](../../../skills/certify-results/SKILL.md) |
| Inputs | Pinned directed edges, endpoint pair, nonnegative integer costs and budget, and a proposed walk |
| Method | [`Route.verify`](../../../examples/verification/assurance/RouteProof.lean) · [`Route.checker`](../../../examples/verification/assurance/RouteProof.lean) |
| Law | [`Route.exactWalk`](../../../examples/verification/assurance/RouteProof.lean) |
| Application | [`Route.admitted`](../../../examples/verification/assurance/RouteProof.lean) |
| Challenge | [`Route.controls`](../../../examples/verification/assurance/RouteProof.lean) |

### integrate-formal-theories

The join succeeds exactly when both indices match the recipient. Its type preserves shared witnesses. The caller defines semantic identity and supplies the assembler. A residual premise remains a function argument.

| Use | Source |
|---|---|
| Decision | [integrate-formal-theories](../../../skills/integrate-formal-theories/SKILL.md) |
| Inputs | Two indexed proof families, a fixed shared index and receiving assembler |
| Method | [`Contribution.tryJoin`](../../../examples/verification/assurance/Obligations.lean) · [`Contribution.join`](../../../examples/verification/assurance/Obligations.lean) · [`Assurance.validation`](../../../examples/verification/assurance/LawPorts.lean) · [`TriangleRules.library`](../../../examples/verification/assurance/TriangleRules.lean) |
| Law | [`Contribution.joint_iff`](../../../examples/verification/assurance/Obligations.lean) · [`Assurance.needs`](../../../examples/verification/assurance/LawPorts.lean) · [`Assurance.afterPlug`](../../../examples/verification/assurance/LawPorts.lean) · [`Assurance.recover`](../../../examples/verification/assurance/LawPorts.lean) · [`Assurance.discharge`](../../../examples/verification/assurance/LawPorts.lean) |
| Application | [`Contribution.pair`](../../../examples/verification/assurance/Obligations.lean) · [`TriangleRules.consumer`](../../../examples/verification/assurance/TriangleRules.lean) · [`TriangleRules.transfer`](../../../examples/verification/assurance/TriangleRules.lean) |
| Challenge | [`Contribution.mismatched`](../../../examples/verification/assurance/Obligations.lean) · [`Assurance.blocked`](../../../examples/verification/assurance/LawPorts.lean) · [`TriangleRules.checkerControl`](../../../examples/verification/assurance/TriangleRules.lean) · [`TriangleRules.scope`](../../../examples/verification/assurance/TriangleRules.lean) |

### maintain-proofs

Every affected consumer must leave the retained region. Unaffected cycles can stay closed. An unrecorded environment change or writer escapes the graph. Register those edges separately.

| Use | Source |
|---|---|
| Decision | [maintain-proofs](../../../skills/maintain-proofs/SKILL.md) |
| Inputs | Complete premise edges, changed sources and a proposed retained region |
| Method | [`Support.closedRegion`](../../../examples/verification/assurance/SupportPaths.lean) · [`Support.within`](../../../examples/verification/assurance/SupportPaths.lean) |
| Law | [`Support.must_replay`](../../../examples/verification/assurance/SupportPaths.lean) · [`Support.closedRegion_iff`](../../../examples/verification/assurance/SupportPaths.lean) · [`Support.within_iff`](../../../examples/verification/assurance/SupportPaths.lean) |
| Application | [`Support.Cases.cycle`](../../../examples/verification/assurance/SupportPaths.lean) |
| Challenge | [`Support.Cases.late`](../../../examples/verification/assurance/SupportPaths.lean) |

### map-formal-prerequisites

A cached term can be reconstructed when the target and every authorized read agree. Check transitive imports, toolchain and axioms in addition to the local key test. A name is insufficient.

| Use | Source |
|---|---|
| Decision | [map-formal-prerequisites](../../../skills/map-formal-prerequisites/SKILL.md) |
| Inputs | An exact application recipe, receiver target, local permissions and revision-specific declarations |
| Method | [`Kernel.Use.current`](../../../examples/verification/assurance/CheckedUse.lean) · [`Kernel.Use.reuse`](../../../examples/verification/assurance/CheckedUse.lean) |
| Law | [`Kernel.Use.current_iff`](../../../examples/verification/assurance/CheckedUse.lean) · [`Kernel.Use.reopened`](../../../examples/verification/assurance/CheckedUse.lean) · [`Kernel.Use.surviving`](../../../examples/verification/assurance/CheckedUse.lean) |
| Application | [`UseCases.survivor`](../../../examples/verification/assurance/CheckedUse.lean) · [`UseCases.sameAnswer`](../../../examples/verification/assurance/CheckedUse.lean) · [`UseCases.separate`](../../../examples/verification/assurance/CheckedUse.lean) |
| Challenge | [`UseCases.drift`](../../../examples/verification/assurance/CheckedUse.lean) |

### map-guarantees

The gap list contains precisely writers without current support. The theorem assumes an accurate writer inventory. Include repairs and indirect mutations.

| Use | Source |
|---|---|
| Decision | [map-guarantees](../../../skills/map-guarantees/SKILL.md) |
| Inputs | An independently enumerated set of writers and a clearance predicate |
| Method | [`Support.gaps`](../../../examples/verification/assurance/SupportPaths.lean) |
| Law | [`Support.covered`](../../../examples/verification/assurance/SupportPaths.lean) · [`Support.missing_iff`](../../../examples/verification/assurance/SupportPaths.lean) |
| Application | [`Support.Cases.repairWriter`](../../../examples/verification/assurance/SupportPaths.lean) |
| Challenge | [`Support.Cases.repairWriter`](../../../examples/verification/assurance/SupportPaths.lean) |

### verify-relative-consistency

A target contradiction would give a base contradiction. Conditional on the base. No consistency claim about Lean, all extensions or arbitrary injections.

| Use | Source |
|---|---|
| Decision | [verify-relative-consistency](../../../skills/verify-relative-consistency/SKILL.md) |
| Inputs | Two explicit calculi, total derivation translation, bottom reflection and base consistency |
| Method | [`Relative.Translation`](../../../examples/verification/assurance/Obligations.lean) · [`Relative.pull`](../../../examples/verification/assurance/Obligations.lean) |
| Law | [`Relative.transfer`](../../../examples/verification/assurance/Obligations.lean) |
| Application | [`Relative.safeConsistent`](../../../examples/verification/assurance/Obligations.lean) |
| Challenge | [`Relative.noTransfer`](../../../examples/verification/assurance/Obligations.lean) · [`Relative.mapAlone`](../../../examples/verification/assurance/Obligations.lean) |

## Certificates and bounds

### certify-numerical-computation

Every covered quotient exists and lies within the certified bounds, including split points. A producer must prove the identities on the original functions. Floating-point roundoff needs a separate model.

| Use | Source |
|---|---|
| Decision | [certify-numerical-computation](../../../skills/certify-numerical-computation/SKILL.md) |
| Inputs | Ordered field, original numerator and denominator, closed subdivision and signed cell identities |
| Method | [`Bounds.supports`](../../../examples/verification/assurance/Enclosures.lean) |
| Law | [`Bounds.uniform`](../../../examples/verification/assurance/Enclosures.lean) · [`Bounds.canceled`](../../../examples/verification/assurance/Enclosures.lean) |
| Application | [`Bounds.Parabola.certified`](../../../examples/verification/assurance/Enclosures.lean) · [`Bounds.Parabola.tight`](../../../examples/verification/assurance/Enclosures.lean) |
| Challenge | [`Bounds.Parabola.sharedZero`](../../../examples/verification/assurance/Enclosures.lean) |

### certify-optimization

Feasible equal objective values certify an attained continuous maximum. Integer, strict and nonlinear constraints require different witnesses.

| Use | Source |
|---|---|
| Decision | [certify-optimization](../../../skills/certify-optimization/SKILL.md) |
| Inputs | Linear inequalities, nonnegative variables, a primal point and dual prices over an ordered field |
| Method | [`Linear.verify`](../../../examples/verification/assurance/LinearBounds.lean) · [`Linear.checker`](../../../examples/verification/assurance/LinearBounds.lean) |
| Law | [`Linear.weakDuality`](../../../examples/verification/assurance/LinearBounds.lean) · [`Finite.mono`](../../../examples/verification/assurance/FiniteSums.lean) · [`Finite.swap`](../../../examples/verification/assurance/FiniteSums.lean) |
| Application | [`Linear.Examples.certified`](../../../examples/verification/assurance/LinearBounds.lean) |
| Challenge | [`Linear.Examples.differentDomain`](../../../examples/verification/assurance/LinearBounds.lean) |

### lift-computational-certificates

Encoding and decoding are inverses. Counting preserves the distinct-vertex predicate. The count theorem uses the supplied list. Coverage and uniqueness of an external enumerator are separate.

| Use | Source |
|---|---|
| Decision | [lift-computational-certificates](../../../skills/lift-computational-certificates/SKILL.md) |
| Inputs | A finite vertex order, one bit per unordered pair and matching triangle tests |
| Method | [`ColorCodes.encode`](../../../examples/verification/assurance/ColorCodes.lean) · [`ColorCodes.decode`](../../../examples/verification/assurance/ColorCodes.lean) |
| Law | [`ColorCodes.once`](../../../examples/verification/assurance/ColorCodes.lean) · [`ColorCodes.count`](../../../examples/verification/assurance/ColorCodes.lean) · [`ColorCodes.strict`](../../../examples/verification/assurance/ColorCodes.lean) |
| Application | [`ColorCodes.six`](../../../examples/verification/assurance/ColorCodes.lean) |
| Challenge | [`ColorCodes.extraBit`](../../../examples/verification/assurance/ColorCodes.lean) |

### solve-constraints

An accepted proof rules out every assignment. A total encoding lifts that conclusion to the source problem. Changing the formula or omitting a legal encoding reopens the application. Rejection does not establish satisfiability.

| Use | Source |
|---|---|
| Decision | [solve-constraints](../../../skills/solve-constraints/SKILL.md) |
| Inputs | Exact clauses and ordered resolution steps ending in a contradiction |
| Method | [`CNF.Resolution.replay`](../../../examples/verification/assurance/Resolution.lean) · [`CNF.Resolution.checker`](../../../examples/verification/assurance/Resolution.lean) |
| Law | [`CNF.Resolution.sound`](../../../examples/verification/assurance/Resolution.lean) · [`CNF.exclude`](../../../examples/verification/assurance/BooleanProblem.lean) |
| Application | [`CNF.Resolution.contradiction`](../../../examples/verification/assurance/Resolution.lean) · [`CNF.Resolution.independentSet`](../../../examples/verification/assurance/Resolution.lean) |
| Challenge | [`CNF.Resolution.wrongInput`](../../../examples/verification/assurance/Resolution.lean) |

### verify-computational-models

The recurrence attains the maximum number of hitting tapes across deterministic history-dependent policies. Divide by the common tape count for probability. Terminal occupancy and unbounded time are different questions.

| Use | Source |
|---|---|
| Decision | [verify-computational-models](../../../skills/verify-computational-models/SKILL.md) |
| Inputs | Fully observed controlled transitions, equally likely tickets and finite horizon including the current state |
| Method | [`Hitting.Model.value`](../../../examples/verification/assurance/ReachValue.lean) · [`Hitting.Model.solve`](../../../examples/verification/assurance/ReachValue.lean) |
| Law | [`Hitting.Model.maximum`](../../../examples/verification/assurance/ReachValue.lean) · [`Hitting.Model.exactCeiling`](../../../examples/verification/assurance/ReachValue.lean) |
| Application | [`Hitting.Trial.horizons`](../../../examples/verification/assurance/ReachValue.lean) |
| Challenge | [`Hitting.Trial.recovery`](../../../examples/verification/assurance/ReachValue.lean) |

### verify-exhaustive-search

An accepted partition covers every assignment exactly once and sums the true counts. Supply the intended predicate and all its variables. The guarantee does not extend to an unbounded space.

| Use | Source |
|---|---|
| Decision | [verify-exhaustive-search](../../../skills/verify-exhaustive-search/SKILL.md) |
| Inputs | A Boolean predicate, prefix, remaining depth and binary report tree |
| Method | [`Cube.check`](../../../examples/verification/assurance/PrefixCover.lean) · [`Cube.checker`](../../../examples/verification/assurance/PrefixCover.lean) |
| Law | [`Cube.exactlyOnce`](../../../examples/verification/assurance/PrefixCover.lean) · [`Cube.partition`](../../../examples/verification/assurance/PrefixCover.lean) |
| Application | [`Cube.Trial.contradiction`](../../../examples/verification/assurance/PrefixCover.lean) · [`Cube.Trial.independentSet`](../../../examples/verification/assurance/PrefixCover.lean) |
| Challenge | [`Cube.Trial.controls`](../../../examples/verification/assurance/PrefixCover.lean) |

### verify-numerics

Accept and reject agree with the exact comparison. A straddling interval asks for refinement. Reference containment is a premise. A scalar error tolerance alone may change the decision.

| Use | Source |
|---|---|
| Decision | [verify-numerics](../../../skills/verify-numerics/SKILL.md) |
| Inputs | An interval containing the reference value and an inclusive lower threshold |
| Method | [`Bounds.verdict`](../../../examples/verification/assurance/Enclosures.lean) |
| Law | [`Bounds.threshold`](../../../examples/verification/assurance/Enclosures.lean) |
| Application | [`Bounds.uniform`](../../../examples/verification/assurance/Enclosures.lean) |
| Challenge | [`Bounds.rounding`](../../../examples/verification/assurance/Enclosures.lean) |

## Discovery and proof planning

### discover-conjectures

Confirmation needs a proof and active support. A checked counterexample refutes the proposed conditional. Discovery and ranking stay external. A decision requires at least one input satisfying the premises.

| Use | Source |
|---|---|
| Decision | [discover-conjectures](../../../skills/discover-conjectures/SKILL.md) |
| Inputs | Fixed domain, premise, conclusion and proposed positive witness or legal exception |
| Method | [`Question.Decision`](../../../examples/verification/assurance/Obligations.lean) · [`Question.challenge`](../../../examples/verification/assurance/Obligations.lean) |
| Law | [`Question.excludes`](../../../examples/verification/assurance/Obligations.lean) · [`Question.noSupport`](../../../examples/verification/assurance/Obligations.lean) |
| Application | [`Question.squareDecision`](../../../examples/verification/assurance/Obligations.lean) |
| Challenge | [`Question.rejected`](../../../examples/verification/assurance/Obligations.lean) · [`Question.changedDomain`](../../../examples/verification/assurance/Obligations.lean) |

### search-formal-proofs

Each success replays the selected term. Search exhaustion leaves a residual request. There is no completeness claim for the generator or fuel limit. Pin the calculus and imported proofs.

| Use | Source |
|---|---|
| Decision | [search-formal-proofs](../../../skills/search-formal-proofs/SKILL.md) |
| Inputs | Exact receiver question, allowed catalog, candidate recipes and attempt budget |
| Method | [`Kernel.Use.search`](../../../examples/verification/assurance/CheckedUse.lean) · [`Kernel.Use.accept`](../../../examples/verification/assurance/CheckedUse.lean) |
| Law | [`Kernel.Use.success`](../../../examples/verification/assurance/CheckedUse.lean) · [`Kernel.Use.faithful`](../../../examples/verification/assurance/CheckedUse.lean) · [`Kernel.Recipe.mem_keys`](../../../examples/verification/assurance/CheckedUse.lean) |
| Application | [`UseCases.byCall`](../../../examples/verification/assurance/CheckedUse.lean) |
| Challenge | [`UseCases.exhausted`](../../../examples/verification/assurance/CheckedUse.lean) · [`UseCases.drift`](../../../examples/verification/assurance/CheckedUse.lean) |

### transfer-proof-methods

Coordinate sum is preserved at every input. The map must be affine on the entire stated space. Checking only the basis loses the offset.

| Use | Source |
|---|---|
| Decision | [transfer-proof-methods](../../../skills/transfer-proof-methods/SKILL.md) |
| Inputs | Affine map of finite coordinates, with sum checks at zero and each basis vector |
| Method | [`Linear.affine`](../../../examples/verification/assurance/LinearBounds.lean) |
| Law | [`Linear.affine_sum`](../../../examples/verification/assurance/LinearBounds.lean) |
| Application | [`Linear.expand`](../../../examples/verification/assurance/LinearBounds.lean) |
| Challenge | [`Linear.Examples.basisAlone`](../../../examples/verification/assurance/LinearBounds.lean) |

## Evidence and research operations

### audit-data-exposure

A closed clean region excludes flagged sources at every path length. A shortest trace certifies exposure. The owner must supply all influencing paths and trustworthy times. Missing times stay unresolved or flagged.

| Use | Source |
|---|---|
| Decision | [audit-data-exposure](../../../skills/audit-data-exposure/SKILL.md) |
| Inputs | Declared influence edges, timestamps and a confirmation cutoff |
| Method | [`Support.exposure`](../../../examples/verification/assurance/SupportPaths.lean) · [`Support.shortest`](../../../examples/verification/assurance/SupportPaths.lean) |
| Law | [`Support.admitted_at`](../../../examples/verification/assurance/SupportPaths.lean) · [`Support.shortest_sound`](../../../examples/verification/assurance/SupportPaths.lean) · [`Support.excluded`](../../../examples/verification/assurance/SupportPaths.lean) |
| Application | [`Support.Cases.onTime`](../../../examples/verification/assurance/SupportPaths.lean) |
| Challenge | [`Support.Cases.late`](../../../examples/verification/assurance/SupportPaths.lean) |

### evaluate-reasoning-agents

The number of selected successes cannot exceed cases with a correct candidate or the roster size. A supplied grade binds an outcome. It cannot identify the causal effect of a model or scaffold.

| Use | Source |
|---|---|
| Decision | [evaluate-reasoning-agents](../../../skills/evaluate-reasoning-agents/SKILL.md) |
| Inputs | Frozen cases, complete candidate logs, independent grade and recorded choice |
| Method | [`Accounting.selected`](../../../examples/verification/assurance/Accounting.lean) · [`Accounting.solved`](../../../examples/verification/assurance/Accounting.lean) |
| Law | [`Accounting.denominators`](../../../examples/verification/assurance/Accounting.lean) · [`Accounting.exactSelection`](../../../examples/verification/assurance/Accounting.lean) |
| Application | [`Accounting.Trial.gap`](../../../examples/verification/assurance/Accounting.lean) |
| Challenge | [`Accounting.Trial.fixedRoster`](../../../examples/verification/assurance/Accounting.lean) |

### reconcile-data

Acceptance is equivalent to matching events with only permitted identical retries. Snapshot completeness and provenance of the reference are external.

| Use | Source |
|---|---|
| Decision | [reconcile-data](../../../skills/reconcile-data/SKILL.md) |
| Inputs | Expected and delivered snapshot events including deletions, identities, payloads and retry policy |
| Method | [`Inventory.check`](../../../examples/verification/assurance/Inventory.lean) · [`Inventory.checker`](../../../examples/verification/assurance/Inventory.lean) |
| Law | [`Inventory.exactCheck`](../../../examples/verification/assurance/Inventory.lean) · [`Inventory.retryPolicy`](../../../examples/verification/assurance/Inventory.lean) |
| Application | [`Inventory.identical`](../../../examples/verification/assurance/Inventory.lean) |
| Challenge | [`Inventory.missingDeletion`](../../../examples/verification/assurance/Inventory.lean) |

## Observation and control

### bound-inverse-problems

The support certificates enclose every feasible value and attain both ends of the interval. Feasibility is per stated domain and target. Discrete observations need a separate bridge to a relaxation.

| Use | Source |
|---|---|
| Decision | [bound-inverse-problems](../../../skills/bound-inverse-problems/SKILL.md) |
| Inputs | Linear feasibility region, specified functional, two attaining points and supporting prices |
| Method | [`Linear.supports`](../../../examples/verification/assurance/LinearBounds.lean) |
| Law | [`Linear.sharp`](../../../examples/verification/assurance/LinearBounds.lean) · [`Calibration.discrete`](../../../examples/verification/assurance/ModelBridges.lean) |
| Application | [`Linear.Examples.inverse`](../../../examples/verification/assurance/LinearBounds.lean) · [`Calibration.interval`](../../../examples/verification/assurance/ModelBridges.lean) |
| Challenge | [`Linear.Examples.supportCheck`](../../../examples/verification/assurance/LinearBounds.lean) · [`Calibration.strictRelaxation`](../../../examples/verification/assurance/ModelBridges.lean) |

### design-representations

Two states with equal inputs and different targets obstruct exact deterministic decoding. An extra observable can remove the obstruction. Predictive quality requires empirical evaluation.

| Use | Source |
|---|---|
| Decision | [design-representations](../../../skills/design-representations/SKILL.md) |
| Inputs | Admissible states, complete decoder inputs and requested output |
| Method | [`Views.Geometry.decoder`](../../../examples/verification/assurance/Views.lean) |
| Law | [`Views.Geometry.impossible`](../../../examples/verification/assurance/Views.lean) |
| Application | [`Views.Geometry.withSignal`](../../../examples/verification/assurance/Views.lean) |
| Challenge | [`Views.Geometry.invalidated`](../../../examples/verification/assurance/Views.lean) |

### verify-regulation

The search constructs a history-based winning policy or rules out all such policies. Universal over modeled successor choices. No guarantee for undisclosed actions, dynamics or an infinite horizon.

| Use | Source |
|---|---|
| Decision | [verify-regulation](../../../skills/verify-regulation/SKILL.md) |
| Inputs | Initial states, safety, finite observations and actions, transition alternatives and horizon |
| Method | [`Sensing.Game.possible`](../../../examples/verification/assurance/ObservationPolicy.lean) · [`Sensing.Game.solve`](../../../examples/verification/assurance/ObservationPolicy.lean) |
| Law | [`Sensing.Game.exactly`](../../../examples/verification/assurance/ObservationPolicy.lean) · [`Sensing.Game.wins`](../../../examples/verification/assurance/ObservationPolicy.lean) · [`Sensing.Game.necessary`](../../../examples/verification/assurance/ObservationPolicy.lean) · [`Sensing.Game.obstruction`](../../../examples/verification/assurance/ObservationPolicy.lean) · [`Sensing.Game.oneStep`](../../../examples/verification/assurance/ModelBridges.lean) |
| Application | [`Sensing.Trial.remembered`](../../../examples/verification/assurance/ObservationPolicy.lean) · [`Sensing.Trial.dispatchCheck`](../../../examples/verification/assurance/ObservationPolicy.lean) |
| Challenge | [`Sensing.Trial.noCommonAction`](../../../examples/verification/assurance/ObservationPolicy.lean) · [`Sensing.Trial.allFail`](../../../examples/verification/assurance/ObservationPolicy.lean) |

### verify-differential-equations

On the interval [a, b], uniform error is at most B + M(b − a)²/8. The analytic expansion must be supplied. The polynomial example proves its own algebraic identities.

| Use | Source |
|---|---|
| Decision | [verify-differential-equations](../../../skills/verify-differential-equations/SKILL.md) |
| Inputs | Interval, endpoint defects bounded by B, nonnegative residual bound M and a two-endpoint expansion |
| Method | [`Dirichlet.expansion`](../../../examples/verification/assurance/Dirichlet.lean) · [`Dirichlet.allowance`](../../../examples/verification/assurance/Dirichlet.lean) |
| Law | [`Dirichlet.certificate`](../../../examples/verification/assurance/Dirichlet.lean) · [`Dirichlet.uniformError`](../../../examples/verification/assurance/Dirichlet.lean) |
| Application | [`Dirichlet.Trial.manufactured`](../../../examples/verification/assurance/Dirichlet.lean) · [`Dirichlet.Trial.attained`](../../../examples/verification/assurance/Dirichlet.lean) |
| Challenge | [`Dirichlet.Trial.boundary`](../../../examples/verification/assurance/Dirichlet.lean) |

## Authorization and information flow

### enforce-authority

Each stored effect matches the full owner, current writer, unexpired lease and body at its commit tick. The model assumes authentic assignments, a monotone clock and a unique job. Check real effects separately.

| Use | Source |
|---|---|
| Decision | [enforce-authority](../../../skills/enforce-authority/SKILL.md) |
| Inputs | Authenticated job owner, grant and serialized actions |
| Method | [`Recipient.respond`](../../../examples/verification/assurance/Recipient.lean) |
| Law | [`Recipient.authorized`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.eachAuthorized`](../../../examples/verification/assurance/Recipient.lean) |
| Application | [`Recipient.installed`](../../../examples/verification/assurance/Recipient.lean) |
| Challenge | [`Recipient.Trial.stale`](../../../examples/verification/assurance/Recipient.lean) |

### protect-data-flow

Equal permitted projections give equal views across calls under the local preservation premises. The channel list and initial relation must be complete. Unmodeled timing and external traces remain open.

| Use | Source |
|---|---|
| Decision | [protect-data-flow](../../../skills/protect-data-flow/SKILL.md) |
| Inputs | Deterministic transitions, permitted projections and every declared recipient channel |
| Method | [`Views.Channel.view`](../../../examples/verification/assurance/Views.lean) |
| Law | [`Views.noninterference`](../../../examples/verification/assurance/Views.lean) · [`Views.Machine.allCalls`](../../../examples/verification/assurance/Views.lean) |
| Application | [`Views.Release.protectedView`](../../../examples/verification/assurance/Views.lean) |
| Challenge | [`Views.Release.lengthLeak`](../../../examples/verification/assurance/Views.lean) · [`Views.Release.controls`](../../../examples/verification/assurance/Views.lean) |

## Implementation checks

### design-interface

The same key and payload recover an existing receipt within the window. Expiry is explicit. Callers must keep the original key and payload. A new key may start another job. Interface quality needs separate review.

| Use | Source |
|---|---|
| Decision | [design-interface](../../../skills/design-interface/SKILL.md) |
| Inputs | Public status and resubmission calls for a scoped job with a lost reply |
| Method | [`Recipient.respond`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.reconcile`](../../../examples/verification/assurance/Recipient.lean) |
| Law | [`Recipient.lostReply`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.expiry`](../../../examples/verification/assurance/Recipient.lean) |
| Application | [`Recipient.Trial.reconcileCheck`](../../../examples/verification/assurance/Recipient.lean) |
| Challenge | [`Recipient.conflict`](../../../examples/verification/assurance/Recipient.lean) |

### validate-boundaries

Success is exactly a positive width and an in-range count whose product equals the length. The host parser separately checks representation limits, units and actual storage.

| Use | Source |
|---|---|
| Decision | [validate-boundaries](../../../skills/validate-boundaries/SKILL.md) |
| Inputs | Natural byte length, width and record cap |
| Method | [`Records.decode`](../../../examples/verification/assurance/WireRecords.lean) · [`Records.parse`](../../../examples/verification/assurance/WireRecords.lean) |
| Law | [`Records.exactCount`](../../../examples/verification/assurance/WireRecords.lean) |
| Application | [`Records.boundaries`](../../../examples/verification/assurance/WireRecords.lean) |
| Challenge | [`Store.Trial.truncated`](../../../examples/verification/assurance/CommitCuts.lean) |

### verify-journey

Check the intended job, payload and complete indexed records after commit. The finite adapter comparison covers the synthetic SQLite fixture. It grants no production authority.

| Use | Source |
|---|---|
| Decision | [verify-journey](../../../skills/verify-journey/SKILL.md) |
| Inputs | One public call, an observed receipt and independent readback of the stored image |
| Method | [`Store.confirms`](../../../examples/verification/assurance/CommitCuts.lean) · [`Store.recover`](../../../examples/verification/assurance/CommitCuts.lean) |
| Law | [`Store.readback`](../../../examples/verification/assurance/CommitCuts.lean) · [`Store.complete`](../../../examples/verification/assurance/CommitCuts.lean) |
| Application | [`AdapterCases.populated`](../../../examples/verification/assurance/AdapterCases.lean) |
| Challenge | [`Store.Trial.truncated`](../../../examples/verification/assurance/CommitCuts.lean) |

## State and concurrency

### design-retries

At most one effect commits and conflicting payloads cannot replace the receipt. The marker must outlive the lookup window. A new key denotes another operation.

| Use | Source |
|---|---|
| Decision | [design-retries](../../../skills/design-retries/SKILL.md) |
| Inputs | Repeated submissions under the same scoped job, payload, tick order and grant model |
| Method | [`Recipient.reconcile`](../../../examples/verification/assurance/Recipient.lean) |
| Law | [`Recipient.atMostOnce`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.original`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.lostReply`](../../../examples/verification/assurance/Recipient.lean) |
| Application | [`Recipient.Trial.reconcileCheck`](../../../examples/verification/assurance/Recipient.lean) |
| Challenge | [`Recipient.conflict`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.expiry`](../../../examples/verification/assurance/Recipient.lean) |

### verify-failure-atomicity

Recovery exposes the old or complete new state and is idempotent. The model assumes an atomic commit marker. Tests stop the writer process. Power loss and filesystem behavior remain outside the test.

| Use | Source |
|---|---|
| Decision | [verify-failure-atomicity](../../../skills/verify-failure-atomicity/SKILL.md) |
| Inputs | Initial state, action, staged journal operations and any prefix cut |
| Method | [`Store.cut`](../../../examples/verification/assurance/CommitCuts.lean) · [`Store.recover`](../../../examples/verification/assurance/CommitCuts.lean) |
| Law | [`Store.everyCut`](../../../examples/verification/assurance/CommitCuts.lean) · [`Store.atomic`](../../../examples/verification/assurance/CommitCuts.lean) · [`Store.idempotent`](../../../examples/verification/assurance/CommitCuts.lean) |
| Application | [`Store.complete`](../../../examples/verification/assurance/CommitCuts.lean) |
| Challenge | [`Store.Trial.truncated`](../../../examples/verification/assurance/CommitCuts.lean) |

### verify-protocol

An accepted write uses the active unexpired writer. Older generations cannot store after reassignment. This is safety of the serialized protocol. Scheduling, authentication and progress remain external.

| Use | Source |
|---|---|
| Decision | [verify-protocol](../../../skills/verify-protocol/SKILL.md) |
| Inputs | Serialized grant, revoke and submit actions for a single job |
| Method | [`Recipient.run`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.respond`](../../../examples/verification/assurance/Recipient.lean) |
| Law | [`Recipient.monotone`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.staleNeverStores`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.eachAuthorized`](../../../examples/verification/assurance/Recipient.lean) |
| Application | [`Recipient.ledger`](../../../examples/verification/assurance/Recipient.lean) |
| Challenge | [`Recipient.Trial.stale`](../../../examples/verification/assurance/Recipient.lean) |

## Coordination and evaluation

### coordinate-workers

A committed result belongs to the assigned writer. A job cannot commit twice. A worker report is insufficient. Inspect the actual recipient and the resource reservations.

| Use | Source |
|---|---|
| Decision | [coordinate-workers](../../../skills/coordinate-workers/SKILL.md) |
| Inputs | Unique job owner, worker, attempt, grant generation and serialized effect time |
| Method | [`Recipient.permits`](../../../examples/verification/assurance/Recipient.lean) |
| Law | [`Recipient.assigned`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.atMostOnce`](../../../examples/verification/assurance/Recipient.lean) · [`Recipient.authorized`](../../../examples/verification/assurance/Recipient.lean) |
| Application | [`Recipient.installed`](../../../examples/verification/assurance/Recipient.lean) |
| Challenge | [`Recipient.Trial.stale`](../../../examples/verification/assurance/Recipient.lean) |

### qualify-agent-workflows

Count each case once, charge every attempt and retain a critical failure through later retries. Grade integrity, workload representativeness and the promotion decision remain independent duties.

| Use | Source |
|---|---|
| Decision | [qualify-agent-workflows](../../../skills/qualify-agent-workflows/SKILL.md) |
| Inputs | Frozen roster, tagged attempts, independent grade, time and cost records |
| Method | [`Accounting.eligible`](../../../examples/verification/assurance/Accounting.lean) · [`Accounting.charge`](../../../examples/verification/assurance/Accounting.lean) |
| Law | [`Accounting.held`](../../../examples/verification/assurance/Accounting.lean) · [`Accounting.everyAttempt`](../../../examples/verification/assurance/Accounting.lean) · [`Accounting.retryAdded`](../../../examples/verification/assurance/Accounting.lean) |
| Application | [`Accounting.Trial.gap`](../../../examples/verification/assurance/Accounting.lean) |
| Challenge | [`Accounting.Trial.fixedRoster`](../../../examples/verification/assurance/Accounting.lean) |

## Transfer trial

### analyze-strategic-interactions

Certify unilateral gains and compare the maximizing welfare profile with stable play. One preselected synthetic transfer. It does not estimate performance on future questions.

| Use | Source |
|---|---|
| Decision | [analyze-strategic-interactions](../../../skills/analyze-strategic-interactions/SKILL.md) |
| Inputs | Two teams, four scheduling options including exit and a separate welfare table |
| Method | [`Observatory.better`](../../../examples/verification/assurance/FreshConsumer.lean) |
| Law | [`Observatory.upper`](../../../examples/verification/assurance/FreshConsumer.lean) · [`Observatory.maxima`](../../../examples/verification/assurance/FreshConsumer.lean) |
| Application | [`Observatory.throughPorts`](../../../examples/verification/assurance/FreshConsumer.lean) · [`Observatory.separateObjective`](../../../examples/verification/assurance/FreshConsumer.lean) |
| Challenge | [`Observatory.omittedExit`](../../../examples/verification/assurance/FreshConsumer.lean) |
