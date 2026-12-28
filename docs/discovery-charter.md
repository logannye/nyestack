# The Epistemic Engine

**Discovery charter for the Epistemic Engine, Research Atlas and NyeStack**

We are building an autonomous reasoning system to discover the deepest structures, symmetries and laws shared across domains of machine-verifiable knowledge.

We suspect that apparently distant fields are connected at a more fundamental level than their separate languages reveal. We want swarms of agents to find connections human researchers might never think to look for, invent the concepts needed to express them and prove exactly what follows. **Interconnectedness is a hypothesis that guides search. Each connection requires its own proof.** Explaining why a proposed unification fails can itself be a discovery.

Our ambition is to discover increasingly fundamental principles from which ever larger regions of verifiable knowledge can be derived and unified. Every checked discovery should give the next investigator something to reason with.

This charter governs the shared discovery program. For the next joint milestone, see the [development roadmap](../ROADMAP.md) and [agent instructions](../AGENTS.md).

[Common grammar](#the-common-grammar) · [Three maps](#three-maps-of-the-same-knowledge) · [Admission](#what-enters-formal-knowledge) · [Obligations](#the-frontier-is-a-graph-of-obligations) · [Correspondences](#correspondences-are-first-class-objects) · [Research handoff](../ROADMAP.md#one-research-handoff)

## Three questions that govern the program

1. **Expression.** What is the smallest sufficient foundation for stating questions, checking answers and translating between theories without losing their meaning?
2. **Unification.** Which independently justified structures and principles explain the greatest diversity of independently meaningful results?
3. **Improvement.** How can an autonomous investigator expand its own ability to discover, establish and reuse knowledge while preserving the standard of proof?

The first question concerns logic. The second concerns the structure of knowledge itself. The third concerns what a growing body of knowledge lets an investigator do next. Keep all three open to revision. No particular calculus, list of patterns or measure of explanatory power is assumed to be uniquely fundamental.

## The common grammar

Start with a small checkable judgment. In a named theory **T** and a well-formed context **Γ**, a term **t** has type **A**.

```text
T | Γ ⊢ t : A
```

The six roles below form the common interface between theories. Each theory must also specify its own formation and inference rules. The interface alone cannot guarantee consistency.

| Role | What every representation must preserve |
| --- | --- |
| Reference | The exact object and version to which an occurrence refers. |
| Type | The admissible objects, or the specification of the evidence sought. |
| Term | A value, construction, function, program or proof inhabiting a type. |
| Context | Ordered binders, definitions, dependencies, hypotheses, levels and conventions that give the judgment meaning. |
| Abstraction | The parameters that may vary together and the conditions the resulting family requires. |
| Application | A valid substitution of actual arguments and evidence, yielding the particular conclusion requested. |

A proposition can be well formed while its proof is missing. A proof of existence can leave a request for a usable witness unanswered. A solution to one instance can leave the general method unknown. Check the requested *kind* of answer as carefully as its content.

Lean is the initial reference kernel. For each theory, say how it handles identity and conversion, functions and dependent types, substitution and composition, quantification, products and sums, induction, recursion and universes. Make absences explicit. Identify what the calculus provides, what is defined and which laws have proofs. Interpretations of other logics must say which judgments survive translation. A proof that another calculus derives a formula establishes that fact about the calculus. Using the formula here requires its own justification.

### Three meanings of fundamental

* **Logical** concerns the grammar and rules a checker must trust. Keep the trusted base small, explicit and independently reviewable.
* **Structural** concerns recurring relationships such as order, distinction, symmetry, observation and composition. The [structural vocabulary](discovery-landscape.md#structural-vocabulary) is a set of research candidates. Agents may add, split, combine or discard ideas. They must supply definitions, instances and laws before using them in a derivation.
* **Explanatory** concerns what a principle actually unifies. Demand recovery of independent results, an account of the distinctions lost and a consequence that the theory was not constructed to reproduce.

An agent may propose axioms for a *class of structures*. Treat them as explicit hypotheses, look for a realization and test their necessity. Changing the trusted foundations is a separate decision. A recurring pattern, a powerful analogy or a useful new notation never acquires the status of an axiom by repetition.

## One frontier across every field

Imagine a map of the questions humanity cares about. Each discipline offers a way in. Its boundary contains both proved results and unresolved questions. The most interesting path may cross the map, through a structure that appears under several names or has yet to receive one.

Any intellectual domain can contribute wherever a precise question and a machine-checkable judgment can be defined. A domain label helps someone find an idea. It must never rule out an otherwise permitted pairing. A field that emerges tomorrow should be able to use a result proved today.

## Three maps of the same knowledge

The maps are three ways to enter **one body of linked objects**. A person or agent can start in any map and reach the other two. Preserve the same question, definitions, evidence and versions throughout.

| View | Starting question | What the other maps reveal |
| --- | --- | --- |
| **Map A · Intellectual domains** | Where does this problem arise? | A question can belong to several fields. Follow it to its formal representation, the structures it uses and the exact claims still unresolved. |
| **Map B · Shared structures** | What stays the same across these settings? | Follow invariants, symmetries, transformations, constraints and proof methods to candidate instances, proved correspondences, counterexamples and missing bridges. |
| **Map C · Formal frontier** | What follows now, and which missing proof would change that? | Inspect the exact proposition, definitions, premises, methods, proof or refutation and dependent uses. Trace each obligation back to the structures and domains it could unlock. |

Map A keeps the original human question in view. Map B is where agents search for universal structures, including ones that have no name yet. Map C is the epistemic frontier. Its outstanding obligations help decide what to investigate next. None of these views gives a denominator for the percentage of a field solved.

A label on A or a resemblance on B can suggest a route. Only a checked argument can change what is established on C. For each claim, distinguish what is **proved**, **conditional**, **refuted** or still **open** at each scope. These descriptions can coexist across different judgments in one investigation. Preserve the proof of a conditional even when its intended application is open. A refutation proves the relevant negation. Distinguish all four from an unformalized suggestion and from an unavailable or withdrawn dependency. Trace support separately for each use.

For example, start in database recovery on A. On B, two histories look identical yet require different outcomes. On C, [a pair of witnesses](../examples/verification/capability/Pilot.lean#L48-L71) rules out the proposed decoder. Start instead from that obstruction on C, follow indistinguishability on B and look for a new question in another field on A. A shared name earns no credit toward the receiving proof.

Use the [landscape of candidate questions](discovery-landscape.md) as an expanding set of leads. It spans formal sciences, computation, nature, engineering, life, institutions, language and the arts. New structures, fields and forms of judgment can enter from any direction. The map should grow when a new concept makes previously invisible questions expressible.

## How agents search

Work in three directions.

* **Backward from a problem.** State what an answer must establish. Reduce it to exact obligations. Save partial arguments with the same objects, bindings and remaining premises so a later investigator can continue them.
* **Forward from a discovery.** Find older questions that a new theorem, definition, construction or counterexample changes. Reconsider them even if they were written before the relevant concept existed.
* **Across fields without a waiting request.** Within the approved budget, compare operations, relations, symmetries, constraints, observables and proof patterns. Seek a shared obstruction, a surprising reduction or a question nobody has posed. Let competing explanations survive until evidence distinguishes them.

## Seek the most general useful law

Ask of every substantial result, **what made this possible, where else does that structure occur, and what can another investigator now prove?**

1. **Find the invariant.** Change the representation. State the transformations, what they preserve and what information they lose. Look for a common reason that the same argument works in different places.
2. **Challenge each assumption.** Remove it and retry the proof. Construct a separating example when the broader claim fails. Exhibit genuine instances so empty hypotheses cannot masquerade as a unification. Keep incomparable laws when weaker assumptions cost a stronger conclusion.
3. **Recover the cases.** Prove how each original setting realizes the abstract objects and recover the motivating conclusions in its own language. A statement can apply everywhere and explain almost nothing.
4. **Predict a new consequence.** Seek an independently chosen problem that contributed nothing to the abstraction. Let a second field supply a missing hypothesis, a sharper law or a counterexample. Bring it back to the first field and ask what else has become solvable.
5. **Turn repeated reasoning into a tool.** A useful proof may yield a construction, a certified decision procedure or a verified algorithm that changes how the swarm itself reasons. Establish the contract for every input in the claimed scope.

A simple example is [one obstruction to discarding information](../README.md#one-proof-three-fields). Two allowed states look identical through a summary but demand different answers. The same proof rules out an exact decoder in several fields. Each repair requires its own argument. In that illustration people chose the examples. We want agents to discover the structure on their own.

## What enters formal knowledge

Name the objects, definitions, assumptions, proposition and required justification. Attach the exact formal object to the question so other investigators can inspect, transform, compose and apply it.

The Engine admits a judgment only with a machine-checked derivation under explicit definitions, hypotheses and a declared trust base. A solver may be fallible if a checked argument connects its certificate to the exact claim. A checked refutation has the same standing as any other theorem. A conditional theorem retains its premises. A finite certificate establishes only what its specification covers.

A proof about a model establishes what follows inside that model. Its fit to nature remains a separate question. Observations, simulations, analogy, statistical confidence, search scores and agent agreement may suggest questions. None establishes a formal premise by itself. A failed attempt or timeout leaves the target open. Admit only the mathematical implication. Keep the claim that any real system satisfies its hypotheses outside the Engine. Never import an observation or experimental claim as a trusted axiom. A checked computation over fixed data establishes only its stated property of that input.

The Atlas can preserve more kinds of evidence than the Engine admits. Keep their kinds, provenance, limits and open obligations visible. NyeStack retains its broader engineering and research uses. This charter governs what the three components together count as formal discovery.

### Admission and correction

The Engine must be able to justify each extension from an agreed starting theory. Pin the calculus and kernel, permitted foundational axioms, definitions, universe levels, imports, environment and entire dependency closure. Reconstruct the intended target independently. Reject placeholders, hidden assumptions, circular support and unverified external verdicts. A proof of soundness for a checker must apply to the actual encoding and check being used.

A new declaration must preserve the meaning of earlier ones. A changed target is a new version. For a joint result, reconstruct the combined context, reconcile names, units, witnesses and shared assumptions, and verify the joint conclusion. Separate proofs of compatible-looking parts cannot establish that the parts work together. Exhibit a joint realization when claiming applicability or existence. Distinguish a proved conditional from a meaningful instance.

Keep the history of mathematical judgments separate from the current support for a use. A new version, correction or changed permission prompts a new decision for the affected recipient. Preserve the old proof with its stated foundations. A fresh reconstruction at the same versions and authority should recover the same supported uses.

Search, ranking, informal meanings and strategy selection can be fallible. They have no power to extend the checked library on their own. New reasoning machinery may generate a result under the incumbent rules. Any change to those rules needs independent verification and authorization under the prior trust policy.

## One knowledge object across all three maps

Treat a field, a structure and a frontier position as ways to find the same versioned work. Many domains may share an object. One question may participate in several structures, have multiple answers and create new questions. Retain the original representation alongside any projection. A common subject can have a stable name while each changed definition, judgment, proof and interpretation gets a distinct version.

The Engine’s original views of **meaning**, **evidence** and **questions** apply inside every map. What is being asserted? Which interpretations fit? What supports this particular conclusion or use? What remains unresolved, and which answers would change that? For example, a structural map must carry both the evidence for a proposed invariant and the obligations of each new interpretation.

| Durable record | Distinctions to preserve |
| --- | --- |
| Subject and theory | A **theory** fixes foundations and declarations. A **definition** introduces a well-formed object. A **structure** specifies operations, relations and laws. An **instance** realizes them with evidence. |
| Question | A **question** fixes an answer type and acceptance condition independently of any solver. An **obligation** is a separately addressable remaining requirement in its original context. |
| Claim | A **proposition** states a possible assertion. Cite it as established only with checked support for that exact statement and polarity. |
| Method | A **method** identifies a reusable construction with its parameterized contract. A **correspondence** states how objects, questions or evidence translate and which laws license that translation. |
| Evidence | A **proof** supplies a derivation. A **witness** includes the required data and justification. A **counterexample** satisfies the premises and defeats the precise conclusion. Record each **dependency** with its version, position and substitution. |
| Check | A **verification record** binds the exact input, judgment, checker, environment, foundations and outcome. Proving a checker accepted some input establishes the target only through an applicable soundness argument. |
| Use | An **application** proves the recipient’s target after instantiation. Separately record the current decision permitting a particular consumer to rely on that derivation for a stated purpose. |

These are obligations for interoperability. Existing projects can retain their own formats. Resolve each occurrence through a source, version and context. An Atlas ID and snapshot locate a record. A digest identifies bytes. Definitional equality, proved equivalence, agreement on selected observations and agreement within an error bound each require different evidence. Substitution in a larger argument requires the surrounding operations to preserve the relevant relation.

## The frontier is a graph of obligations

The status of an investigation cannot be captured by a single label.

| Dimension | Distinguish |
| --- | --- |
| Formation | An idea awaiting formalization, a defined object and a well-formed question or conjecture. |
| Judgment | A proof of the target, a proof of its negation, or neither in the current investigation. A claim of independence requires a separate metatheorem relative to specified foundations. |
| Scope | A bounded domain, a named approximation, an explicit conditional or the full requested quantifiers. Different scopes can have different answers. |
| Progress | A proposed strategy, a checked reduction with residual obligations, a completed application or a failed attempt. |
| History and use | Current support, unavailable evidence, withdrawal, supersession or reopening for one recipient. Keep authorization separate from mathematical validity. |

Suppose a theorem proves **P and Q imply R**. A second route proves **S implies R**. Represent each derivation as one typed, directed hyperedge. Its inputs are required **together**. Routes to the same conclusion are **alternatives**. Keep binder order, repeated arguments, dependencies between inputs and shared witnesses. Two existing witnesses need not be the same witness.

After proving P, retain the proof of the implication and the exact remaining Q. If S is also established, R can be supported while the first route is still open. Withdrawing S reopens the use that relied on it. Another proof of R may survive, but a recipient must check its replacement before relying on it. A bounded result about Q answers only its stated subproblem. Once Q arrives, recheck the original application. A stored citation to R cannot justify its own premise.

Ground support in foundations and checked derivations. A circular set of promises supplies no base case. An induction or fixed-point argument needs its own checked rule. If both a judgment and its negation appear supported in the same context, isolate the conflict and inspect the assumptions, versions and checker before reliance. Voting cannot resolve it.

Ask which missing premise would unlock the most **distinct** investigations. Count a jointly required set as a set, account for alternatives and shared work, and separate plans that *could* suffice from checked solutions. A smallest set claim requires a specified search space, cost and proof of minimality.

## How a connection becomes usable

For each transfer, link four parts of those records from the original question to the returned answer.

| Record | What a future investigator needs |
| --- | --- |
| **Result** | The precise judgment, context, version, assumptions, proof or certificate, verifier and dependencies. |
| **Requirement** | The recipient’s independently stated target or missing premise, bindings, acceptable evidence and intended use. |
| **Adapter** | A checked translation of definitions, hypotheses, witnesses and conclusions. State its direction, domain of validity and losses. |
| **Use** | The exact application checked in the receiving project under its own pins and permissions, with evidence it can replay. |

If one translation takes A to B and another takes B to C, check that both mean the same B. Prove that the second preserves what the first requires. Return the needed answer to A. A reduction may work in only one direction. Equivalence requires both directions and the claimed round-trip laws. A claim that two routes agree needs a proof of agreement.

Preserve alternative derivations and test for circular support. Try a nearby case that must fail. When a proof, assumption, version or permission changes, reopen the dependent uses and recheck any surviving alternatives. Restoration requires a fresh decision. A clean reconstruction should recover the same supported answers and open questions.

### Correspondences are first-class objects

A question **Q = (D, P)** specifies an answer type D and an acceptance predicate P. An answer supplies a value d and a proof of P(d). For a reduction from a recipient question R to a supplier question S, the question travels toward the supplier. The answer travels back.

```text
decode : D_S → D_R
sound  : ∀ s, P_S(s) → P_R(decode(s))
```

A verified route carries both parts. Two routes compose when the intermediate question agrees or a checked adapter relates the two versions. Returning an answer along the chain must satisfy the original acceptance condition. A decoder for positive witnesses does not in general transport impossibility. An unsuccessful search for a supplier witness proves neither statement.

For a family of requests, make the translation of each request explicit. Index the decoder and soundness proof by that request, its parameters and its remaining assumptions. Preserve the actual witness and dependent substitutions. Extend to foreign theories, effects, approximation and resource bounds only when the corresponding interpretation, refinement and composition laws are available.

| Kind of relation | What must be shown before relying on it |
| --- | --- |
| Analogy | Generate a question. It carries no inference. |
| Embedding or homomorphism | For a homomorphism, prove the specified preservation laws. For an embedding, also establish the required injectivity and reflection laws of that theory. |
| Isomorphism, categorical equivalence or duality | Provide the inverse or coherent comparisons required at the claimed level. Track any reversal. |
| Quotient or abstraction | Prove that the requested observation factors through the discarded distinctions. Otherwise seek a separating pair. |
| Refinement, simulation or bisimulation | Specify the behaviors, observations and direction. Match both directions when that is the claim. |
| Reduction or interpretation | Translate the exact problem or theory, account for every side condition and reconstruct the required answer or inference. |
| Approximation | Bind the metric, regime, units, horizon, error propagation and total budget. Keep estimates distinct from exact equality. |
| Generalization or specialization | Show the relationship between the hypotheses and conclusions. Recover concrete instances with actual proofs. |

Use category theory, logic, dependent types and universal algebra as tools for expressing these laws. For example, investigate objects through their maps into and out of other objects, and through their universal properties. A finite sample of matching observations is a search heuristic. A Yoneda-style identification would require the appropriate category, a natural isomorphism of the corresponding representable functors and the embedding theorem under its actual hypotheses.

### What a commuting diagram buys

For dynamics f on X and g on Y, ask for a map h from X to Y with **h ∘ f = g ∘ h**. The next obligation is to prove **h ∘ fⁿ = gⁿ ∘ h** by induction for every natural number n. To recover an observation on X from Y, also show that the observation factors through h. A proof about trajectories can still leave the requested observable unresolved. See [transport through sequences](../skills/engineering-mode/references/WordTransport.lean) and [recovery from observations](../skills/engineering-mode/references/Observation.lean) for related formal patterns.

A useful adversarial case comes from aggregating paths. One transition into a destination class and two transitions into it agree on reachability but differ in multiplicity. A transfer that forgets duplicates must distinguish the Boolean question from the counting question. Ask which operation makes duplicates immaterial, whether it is necessary and how much information must be retained to recover the count. Keep this illustration a proposed test until its specific representation and proofs are checked.

## Who owns each decision

| Participant | Responsibility |
| --- | --- |
| Researcher and receiving project | Set the problem, intended meaning, permitted inputs, assumptions, resources, stop conditions and consequential uses. Judge significance. |
| Epistemic Engine | Represent formal questions, search for reductions, propose new questions and abstractions, compose derivations and expose unresolved premises. |
| NyeStack and its agents | Organize and challenge independent approaches, allocate authorized work, invoke specialist methods, produce artifacts and verify the combined outcome. |
| Proof kernels and verified checkers | Check the exact formal judgment against the agreed foundations. |
| Research Atlas | Index permitted results, methods, requirements, failed approaches and uses. Help a question find a supplier and a discovery find recipients. |
| Originating projects and Research Storage | Preserve original evidence, authority and provenance. Support reproducible verification and recovery within the permitted boundary. |

The Engine must be able to reason over a self-contained library. Projects can retain their own definitions. A private catalog can accelerate discovery without becoming part of the proof or conferring access. Missing evidence leaves the corresponding use open.

Autonomy means choosing intermediate mathematics within a mandate. Keep the target, verification standard, authority, budget and stopping conditions fixed. An agent that proposes a new method cannot promote it by changing its own grader, permissions or test set.

## How a swarm learns to ask better questions

Work from foundations through constructions and structures to general principles, theories and specialized consequences. Work back from specialized results to candidate common laws. **Derivation can establish consequences. Abstraction proposes what to try proving next.** Preserve the evidence for each direction.

An investigator should be able to find a connection without field names or a prepared pairing. Search for a common expression, a shared subtheory, an invariant, a symmetry, a better representation or an obstruction. Try a quotient, refinement, dual construction, factorization or new definition. Compare competing choices against the original uses. Prefer a constructive method when future work needs an algorithm or witness. Let a new theorem trigger a search for older obligations. Let a new obligation trigger a search for earlier results. A match creates a candidate task within the current mandate.

Treat a failed transfer as a question with alternatives. Was a definition missing, an operation unavailable, a distinction lost, a hypothesis too weak or too strong, or a proof method inadequate? Can the failure be localized to a minimal counterexample? A repeated failure can motivate a new mathematical language. It does not establish that invention is necessary.

Return the new concept to the cases that suggested it. Prove a boundary, seek an application outside those cases and test whether the resulting method can become a verified tool for other investigators. Keep a record of what inspired the search separately from the formal premises the proof actually uses.

### What deserves priority

Seek the smallest independently justified set of principles that recovers the greatest diversity of independently meaningful results. Count the work hidden in the definitions, assumptions, translations, witnesses, decoders and proofs. A definition that stores the answers or a theorem that simply lists the original cases explains little.

Compare reach, strength of conclusion, independence of the applications, removed assumptions, constructive content, composability, robustness, new trust requirements, novelty and further discoveries enabled. Preserve tradeoffs. To claim strict generality, prove recovery of the narrower result and identify a genuinely new admissible case or a precise separation. Require a named comparison class for any claim of minimality. Search priorities can be speculative. Claims of progress need evidence.

### How reasoning improves itself

A new theorem may yield a stronger procedure for generating conjectures, finding obstructions or checking certificates. State the procedure’s contract, prove the part that downstream users will rely on and connect the proof to the implementation. A method’s correctness and its practical advantage are separate questions. Compare a proposed replacement against the incumbent on fresh work under fixed conditions. Keep evaluation, authority and changes to the trusted base outside the control of the proposing method.

## What would demonstrate a breakthrough?

Distinguish four claims. Use the [three independent investigations](../ROADMAP.md#the-decisive-test-of-compounding) to test the strongest one.

* **A valid result** has a replayable proof of the intended statement. Check fidelity, dependencies and trust assumptions separately.
* **Unification** explains the original cases with one law and verified interpretations. Its reach grows when an independent application succeeds or a proved boundary explains why it stops.
* **Autonomous discovery** requires evidence of what agents chose without hints. Preserve who supplied the problems, representation, bridge and intermediate steps. Separate mathematical originality and significance from machine verification through review of prior work.
* **Compounding** requires a later investigation to gain from successive discoveries. Compare with strong direct reasoning, retrieval and ordinary checked reuse on fresh tasks under equal resources. Charge for search, verification, persistence, correction, repair and replay. Withdraw each claimed contribution with its dependents, keep independent alternatives and permit paid rediscovery. Require an advantage after corrections. For a claim of essential dependence, the linked answer must be lost on each required removal under the agreed budget.

A larger catalog, more links or a successful replay can be valuable without demonstrating these stronger claims. Keep negative findings and inconclusive comparisons available to the next investigator.

## Keeping one direction

This is the single source of truth for the program’s purpose, formal boundary and standards of discovery. The [roadmap](../ROADMAP.md) orders the work. The [landscape](discovery-landscape.md) supplies examples and an extensible vocabulary. Component plans translate it into local tests. Project instructions and current owner decisions govern authority. Source, verified records and current receipts determine what has actually been established.

When older plans conflict with this direction, preserve their historical claims and constraints. A dated plan cannot restart a paused investigation or turn a proposal into evidence. Change this charter first when the owner changes the mission, then reconcile the roadmaps, startup instructions and affected checks together. Keep examples illustrative and leave the set of fields open.
