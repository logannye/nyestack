# A landscape of formalizable questions

Use the [foundations program](foundations.md) to move from a subject to concrete example statements, ordered hypotheses and receiving checks. Keep this broader landscape available for questions beyond the indexed set.

[Discovery charter](discovery-charter.md#three-maps-of-the-same-knowledge) · [Development roadmap](../ROADMAP.md) · [A · Domains](#map-a) · [B · Structures](#map-b) · [C · Formal frontier](#map-c) · [Structural vocabulary](#structural-vocabulary) · [Discovery operations](#ways-to-invent-a-concept)

**An invitation to search.** These are possible lines of inquiry. No entry by itself claims that a problem is open, proved, new or already represented in a library. The lists are deliberately incomplete. Add an unfamiliar field, structure or form of judgment when it clarifies a real problem.

## How to use these maps

Start anywhere. From a discipline on A, choose a question and follow one suggested structure on B or one possible form of claim on C. From B or C, follow the numbered links back to the relevant groups on A. The numbers locate examples in this document. They carry no rank or priority. Each association is an editorial suggestion that agents should challenge.

For an actual investigation, replace a prompt with a precise statement. Keep the same versioned object and evidence across all three views. Inspect the original proof, assumptions, definitions and permissible uses. Use a checked correspondence and an actual receiving application to connect it to another domain.

**A worked route.** Start at [database theory](#a08). An older and a newer history may look the same, yet require different answers to a later update. Follow [information loss](#b20) to the [impossibility](#c04) of exact recovery. The [Lean source](../examples/verification/capability/Pilot.lean#L17-L71) gives the general obstruction and the specific deletion example. What additional information would repair the observation in a different system? That is a new question requiring its own interpretation and proof.

<a id="map-a"></a>

## Map A · Intellectual domains

The first 22 groups contain ten disciplines each. A further 40 examples illustrate how the map can grow. Each question can connect to many structures and many kinds of claims. A single suggestion per column keeps the table readable.

1. [Logic and the foundations of knowledge](#a01)
2. [Abstract mathematical structures](#a02)
3. [Numbers, discrete structures and combinatorics](#a03)
4. [Geometry, topology and spatial structure](#a04)
5. [Analysis, continuous mathematics and dynamics](#a05)
6. [Probability, statistics and inference](#a06)
7. [Theoretical computer science](#a07)
8. [Software, hardware and digital infrastructure](#a08)
9. [Information, communication and representation](#a09)
10. [Artificial intelligence and machine learning](#a10)
11. [Classical and mathematical physics](#a11)
12. [Quantum physics and fundamental interactions](#a12)
13. [Relativity, cosmology and space science](#a13)
14. [Chemistry, materials and molecular structure](#a14)
15. [Earth, environmental and planetary sciences](#a15)
16. [Control, electrical and autonomous systems](#a16)
17. [Mechanical, structural and physical engineering](#a17)
18. [Optimization, operations and computational science](#a18)
19. [Biology, evolution and living systems](#a19)
20. [Neuroscience, cognition and healthcare](#a20)
21. [Economics, institutions and collective behavior](#a21)
22. [Philosophy, language, law and the arts](#a22)
23. [Further frontiers](#a23)

<a id="a01"></a>

### 01 · Logic and the foundations of knowledge

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Mathematical logic | Validity of deductions, consistency relationships and logical consequences. | [Self-reference](#b15) | [Independence](#c18) |
| Propositional logic | Satisfiability, equivalence and completeness of inference systems. | [Representation](#b26) | [Equivalence](#c05) |
| Predicate logic | Quantified implications and relationships between predicates. | [Order and hierarchy](#b30) | [Universal truth](#c01) |
| Modal logic | Formal relationships involving necessity, possibility and accessibility. | [Reachability](#b22) | [Sufficiency](#c07) |
| Temporal logic | Properties that must hold throughout the evolution of a system. | [Reachability](#b22) | [Necessity](#c06) |
| Proof theory | Normalization, proof transformations and consistency-strength relationships. | [Transformation](#b28) | [Convergence](#c10) |
| Model theory | Definability, expressiveness and relationships between mathematical structures. | [Indistinguishability](#b27) | [Equivalence](#c05) |
| Set theory | Cardinality, hierarchy, independence and consequences of alternative axioms. | [Self-reference](#b15) | [Independence](#c18) |
| Type theory | Type safety, normalization and constructive representations of propositions. | [Composition](#b05) | [Composability](#c16) |
| Constructive mathematics | Existence claims accompanied by explicit witnesses and algorithms. | [Recursion](#b04) | [Construction](#c03) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a02"></a>

### 02 · Abstract mathematical structures

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Abstract algebra | Laws governing algebraic operations and their compositions. | [Composition](#b05) | [Universal truth](#c01) |
| Group theory | Symmetries, group actions, classifications and invariants. | [Symmetry](#b01) | [Invariance](#c09) |
| Ring theory | Ideals, decompositions and algebraic identities. | [Transformation](#b28) | [Equivalence](#c05) |
| Field theory | Properties of field extensions and algebraic dependence. | [Representation](#b26) | [Existence](#c02) |
| Linear algebra | Rank, dimension, eigenstructure and linear transformations. | [Transformation](#b28) | [Invariance](#c09) |
| Multilinear algebra | Tensor identities and coordinate-independent relationships. | [Invariance](#b06) | [Invariance](#c09) |
| Representation theory | How abstract symmetries act on vector spaces. | [Symmetry](#b01) | [Equivalence](#c05) |
| Category theory | Composition, functoriality, universal properties and equivalences. | [Composition](#b05) | [Composability](#c16) |
| Order theory | Partial orders, monotonicity, lattices and fixed points. | [Fixed points](#b23) | [Existence](#c02) |
| Universal algebra | Laws shared by entire classes of algebraic systems. | [Universality](#b13) | [Universal truth](#c01) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a03"></a>

### 03 · Numbers, discrete structures and combinatorics

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Arithmetic | Identities, divisibility and properties of number systems. | [Recursion](#b04) | [Universal truth](#c01) |
| Number theory | Properties of integers, primes and arithmetic functions. | [Invariance](#b06) | [Universal truth](#c01) |
| Analytic number theory | Distributional theorems and rigorous asymptotic estimates. | [Scale dependence](#b14) | [Approximation](#c15) |
| Algebraic number theory | Structural properties of algebraic number fields. | [Symmetry](#b01) | [Equivalence](#c05) |
| Combinatorics | Enumeration, existence, arrangements and extremal bounds. | [Optimization](#b09) | [Existence](#c02) |
| Graph theory | Connectivity, coloring, paths, flows and structural invariants. | [Topology](#b18) | [Invariance](#c09) |
| Ramsey theory | Conditions under which ordered substructures become unavoidable. | [Local-to-global structure](#b25) | [Sufficiency](#c07) |
| Matroid theory | Independence, exchange properties and optimization guarantees. | [Order and hierarchy](#b30) | [Optimality](#c08) |
| Design theory | Existence and properties of balanced combinatorial arrangements. | [Symmetry](#b01) | [Construction](#c03) |
| Discrete geometry | Packing, covering, tiling and geometric extremal problems. | [Optimization](#b09) | [Optimality](#c08) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a04"></a>

### 04 · Geometry, topology and spatial structure

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Euclidean geometry | Congruence, constructions and geometric relationships. | [Symmetry](#b01) | [Invariance](#c09) |
| Non-Euclidean geometry | Consequences of alternative curvature and parallelism axioms. | [Invariance](#b06) | [Invariance](#c09) |
| Differential geometry | Curvature, geodesics and properties of smooth manifolds. | [Transformation](#b28) | [Invariance](#c09) |
| Algebraic geometry | Properties of spaces defined by polynomial equations. | [Representation](#b26) | [Equivalence](#c05) |
| Topology | Continuity, compactness, connectedness and topological equivalence. | [Topology](#b18) | [Invariance](#c09) |
| Algebraic topology | Homology, homotopy and invariants of spaces. | [Topology](#b18) | [Invariance](#c09) |
| Geometric topology | Embeddings, manifolds and transformations of geometric objects. | [Topology](#b18) | [Equivalence](#c05) |
| Knot theory | Knot invariants and proofs distinguishing topological configurations. | [Invariance](#b06) | [Invariance](#c09) |
| Convex geometry | Separation, containment and extremal geometric properties. | [Duality](#b03) | [Necessity](#c06) |
| Symplectic geometry | Structure-preserving transformations and Hamiltonian geometry. | [Conservation](#b02) | [Invariance](#c09) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a05"></a>

### 05 · Analysis, continuous mathematics and dynamics

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Real analysis | Limits, derivatives, integrals and convergence. | [Order and hierarchy](#b30) | [Convergence](#c10) |
| Complex analysis | Analytic continuation, contour integrals and properties of analytic functions. | [Transformation](#b28) | [Universal truth](#c01) |
| Functional analysis | Norms, operators and infinite-dimensional spaces. | [Duality](#b03) | [Existence](#c02) |
| Measure theory | Integration, measurable structures and convergence theorems. | [Stochasticity](#b29) | [Convergence](#c10) |
| Harmonic analysis | Frequency decompositions and properties of transforms. | [Spectral structure](#b16) | [Equivalence](#c05) |
| Operator theory | Spectra, self-adjointness and operator inequalities. | [Spectral structure](#b16) | [Invariance](#c09) |
| Ordinary differential equations | Existence, uniqueness and dependence on initial conditions. | [Fixed points](#b23) | [Existence](#c02) |
| Partial differential equations | Regularity, existence, conservation laws and solution bounds. | [Local-to-global structure](#b25) | [Existence](#c02) |
| Dynamical systems | Stability, bifurcations, attractors and invariant sets. | [Feedback](#b10) | [Stability](#c11) |
| Ergodic theory | Recurrence and relationships between time and ensemble averages. | [Stochasticity](#b29) | [Convergence](#c10) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a06"></a>

### 06 · Probability, statistics and inference

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Probability theory | Distributional identities, independence and probability bounds. | [Stochasticity](#b29) | [Probability](#c14) |
| Stochastic processes | Transition probabilities, stopping times and long-run behavior. | [Stochasticity](#b29) | [Probability](#c14) |
| Martingale theory | Conditional expectation identities and concentration inequalities. | [Stochasticity](#b29) | [Universal truth](#c01) |
| Mathematical statistics | Bias, consistency, efficiency and estimator properties. | [Identifiability](#b19) | [Sufficiency](#c07) |
| Bayesian inference | Posterior identities and guarantees under specified priors and likelihoods. | [Transformation](#b28) | [Universal truth](#c01) |
| Frequentist inference | Coverage probabilities and error-rate guarantees. | [Stochasticity](#b29) | [Probability](#c14) |
| Causal inference | Identifiability of causal quantities under explicit assumptions. | [Causality](#b17) | [Necessity](#c06) |
| Experimental design | Optimality and identifiability properties of measurement designs. | [Optimization](#b09) | [Optimality](#c08) |
| Statistical decision theory | Risk bounds and optimality of decision rules. | [Optimization](#b09) | [Optimality](#c08) |
| Uncertainty quantification | Propagation and rigorous enclosure of uncertain quantities. | [Stochasticity](#b29) | [Approximation](#c15) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a07"></a>

### 07 · Theoretical computer science

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Computability theory | Which problems admit algorithms and which are undecidable. | [Self-reference](#b15) | [Impossibility](#c04) |
| Computational complexity | Relationships between complexity classes and resource bounds. | [Resource constraints](#b24) | [Complexity](#c13) |
| Algorithm design | Correctness, termination and performance guarantees. | [Recursion](#b04) | [Complexity](#c13) |
| Data structures | Representation invariants and operation costs. | [Invariance](#b06) | [Invariance](#c09) |
| Automata theory | Language recognition, state equivalence and minimization. | [Indistinguishability](#b27) | [Equivalence](#c05) |
| Formal language theory | Expressiveness, grammar equivalence in decidable cases and parsing. | [Recursion](#b04) | [Computability](#c12) |
| Circuit complexity | Bounds on the size and depth of computational circuits. | [Resource constraints](#b24) | [Complexity](#c13) |
| Communication complexity | Information exchange required for distributed computations. | [Information loss](#b20) | [Complexity](#c13) |
| Lambda calculus | Reduction, equivalence and computational expressiveness. | [Recursion](#b04) | [Equivalence](#c05) |
| Programming language theory | Semantics, type safety and program equivalence. | [Composition](#b05) | [Composability](#c16) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a08"></a>

### 08 · Software, hardware and digital infrastructure

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Software engineering | Functional correctness and adherence to specifications. | [Composition](#b05) | [Composability](#c16) |
| Compiler engineering | Preservation of program semantics through compilation. | [Transformation](#b28) | [Invariance](#c09) |
| Operating systems | Memory isolation, authorization and implementation correctness. | [Invariance](#b06) | [Invariance](#c09) |
| Computer architecture | Instruction execution and processor correctness. | [Representation](#b26) | [Equivalence](#c05) |
| Digital electronics | Logical equivalence and behavior of sequential circuits. | [Transformation](#b28) | [Equivalence](#c05) |
| Concurrent systems | Race freedom, synchronization and progress under stated scheduling assumptions. | [Reachability](#b22) | [Sufficiency](#c07) |
| Distributed systems | Consensus, consistency and fault tolerance under explicit failure models. | [Local-to-global structure](#b25) | [Impossibility](#c04) |
| Database theory | Transaction isolation, query equivalence and integrity constraints. | [Information loss](#b20) | [Refutation](#c17) |
| Computer networking | Routing behavior, delivery properties and protocol correctness. | [Reachability](#b22) | [Stability](#c11) |
| Cybersecurity | Enforcement of access-control and information-flow policies. | [Invariance](#b06) | [Invariance](#c09) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a09"></a>

### 09 · Information, communication and representation

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Information theory | Entropy relationships, information bounds and channel capacity. | [Entropy](#b07) | [Complexity](#c13) |
| Coding theory | Error-correction guarantees and code properties. | [Error correction](#b21) | [Sufficiency](#c07) |
| Data compression | Lossless reconstruction and compression limits. | [Information loss](#b20) | [Necessity](#c06) |
| Algorithmic information theory | General relationships involving description length and randomness. | [Resource constraints](#b24) | [Complexity](#c13) |
| Signal processing | Reconstruction, filtering and sampling guarantees. | [Spectral structure](#b16) | [Sufficiency](#c07) |
| Communication theory | Transmission guarantees under specified channel models. | [Entropy](#b07) | [Optimality](#c08) |
| Estimation theory | Recoverability and optimal estimation under noise models. | [Identifiability](#b19) | [Optimality](#c08) |
| Inverse problems | Whether hidden states can be uniquely reconstructed from observations. | [Identifiability](#b19) | [Necessity](#c06) |
| Differential privacy | Privacy guarantees for formally specified mechanisms and their composition. | [Indistinguishability](#b27) | [Composability](#c16) |
| Knowledge representation | Logical consistency and consequences of structured knowledge. | [Representation](#b26) | [Equivalence](#c05) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a10"></a>

### 10 · Artificial intelligence and machine learning

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Computational learning theory | Learnability, sample complexity and generalization bounds. | [Universality](#b13) | [Complexity](#c13) |
| Neural network theory | Expressiveness, approximation properties and architecture constraints. | [Representation](#b26) | [Approximation](#c15) |
| Deep learning verification | Output bounds and robustness within specified input regions. | [Invariance](#b06) | [Stability](#c11) |
| Optimization for machine learning | Convergence of training procedures under explicit conditions. | [Optimization](#b09) | [Convergence](#c10) |
| Reinforcement learning | Policy optimality, regret and convergence in defined environments. | [Feedback](#b10) | [Optimality](#c08) |
| Automated reasoning | Soundness and completeness of inference procedures. | [Recursion](#b04) | [Sufficiency](#c07) |
| Automated planning | Plan feasibility, goal achievement and optimality. | [Reachability](#b22) | [Optimality](#c08) |
| Multi-agent intelligence | Coordination, agreement and strategic behavior under formal rules. | [Equilibrium](#b08) | [Existence](#c02) |
| Probabilistic programming | Correctness of inference transformations and distributional semantics. | [Stochasticity](#b29) | [Equivalence](#c05) |
| AI safety | Enforcement of precisely specified behavioral constraints and action boundaries. | [Reachability](#b22) | [Sufficiency](#c07) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a11"></a>

### 11 · Classical and mathematical physics

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Classical mechanics | Equations of motion and conservation laws. | [Conservation](#b02) | [Invariance](#c09) |
| Lagrangian mechanics | Variational principles and Euler–Lagrange equations. | [Symmetry](#b01) | [Invariance](#c09) |
| Hamiltonian mechanics | Canonical transformations and conserved quantities. | [Conservation](#b02) | [Invariance](#c09) |
| Continuum mechanics | Stress, strain and consequences of constitutive assumptions. | [Local-to-global structure](#b25) | [Universal truth](#c01) |
| Fluid dynamics | Properties of flows, conservation equations and stability. | [Conservation](#b02) | [Stability](#c11) |
| Thermodynamics | Relationships among state functions and idealized processes. | [Entropy](#b07) | [Universal truth](#c01) |
| Statistical mechanics | Relationships between microscopic models and macroscopic observables. | [Phase transitions](#b12) | [Convergence](#c10) |
| Electromagnetism | Consequences of Maxwell's equations and boundary conditions. | [Conservation](#b02) | [Universal truth](#c01) |
| Optics | Wave propagation, interference and optical transformations. | [Transformation](#b28) | [Equivalence](#c05) |
| Acoustics | Resonance, wave behavior and propagation bounds. | [Spectral structure](#b16) | [Existence](#c02) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a12"></a>

### 12 · Quantum physics and fundamental interactions

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Quantum mechanics | Properties of states, operators, measurements and evolution. | [Spectral structure](#b16) | [Probability](#c14) |
| Quantum foundations | Bell inequalities, contextuality and limits on classes of physical theories. | [Indistinguishability](#b27) | [Impossibility](#c04) |
| Quantum information theory | Entanglement properties, entropy inequalities and channel behavior. | [Entropy](#b07) | [Invariance](#c09) |
| Quantum computing | Correctness of quantum algorithms and circuit transformations. | [Composition](#b05) | [Composability](#c16) |
| Quantum error correction | Conditions for detecting and correcting specified errors. | [Error correction](#b21) | [Sufficiency](#c07) |
| Quantum field theory | Operator identities, perturbative expansions and mathematical field properties. | [Symmetry](#b01) | [Universal truth](#c01) |
| Particle physics | Symmetry representations and permitted interactions under a theory. | [Symmetry](#b01) | [Necessity](#c06) |
| Condensed matter physics | Ground-state properties, phase structure and spectral statements. | [Phase transitions](#b12) | [Existence](#c02) |
| Quantum statistical mechanics | Equilibrium states and thermodynamic limits under specified assumptions. | [Equilibrium](#b08) | [Convergence](#c10) |
| Quantum gravity | Consistency and consequences of proposed mathematical formulations of quantum spacetime. | [Universality](#b13) | [Existence](#c02) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a13"></a>

### 13 · Relativity, cosmology and space science

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Special relativity | Lorentz invariance, causal order and spacetime relationships. | [Invariance](#b06) | [Invariance](#c09) |
| General relativity | Properties of spacetime metrics and solutions to Einstein's equations. | [Causality](#b17) | [Existence](#c02) |
| Gravitational physics | Geometric consequences of gravitational theories. | [Conservation](#b02) | [Universal truth](#c01) |
| Black hole physics | Horizon properties and causal structure in specified geometries. | [Causality](#b17) | [Necessity](#c06) |
| Holography | Exact correspondences between specified bulk and boundary models. | [Duality](#b03) | [Equivalence](#c05) |
| Cosmology | Consequences of cosmological equations and initial conditions. | [Scale dependence](#b14) | [Convergence](#c10) |
| Astrophysics | Stability and evolution of idealized stellar and gravitational systems. | [Equilibrium](#b08) | [Stability](#c11) |
| Astronomy | Constraints and identifiability of astronomical observation models. | [Identifiability](#b19) | [Necessity](#c06) |
| Celestial mechanics | Orbital dynamics, perturbations and stability conditions. | [Conservation](#b02) | [Stability](#c11) |
| Astrodynamics and space travel | Trajectory feasibility, reachability and optimal control. | [Reachability](#b22) | [Construction](#c03) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a14"></a>

### 14 · Chemistry, materials and molecular structure

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Quantum chemistry | Bounds on energies and properties of mathematical molecular models. | [Spectral structure](#b16) | [Approximation](#c15) |
| Physical chemistry | Thermodynamic and statistical relationships. | [Equilibrium](#b08) | [Universal truth](#c01) |
| Mathematical chemistry | Structural identities and combinatorial properties of abstract chemical systems. | [Representation](#b26) | [Universal truth](#c01) |
| Chemical graph theory | Graph equivalence, symmetry and structural invariants. | [Symmetry](#b01) | [Equivalence](#c05) |
| Crystallography | Space groups, lattice symmetries and geometric classifications. | [Symmetry](#b01) | [Invariance](#c09) |
| Materials science | Properties of idealized lattice and continuum models. | [Scale dependence](#b14) | [Stability](#c11) |
| Solid-state physics | Band structures, spectral gaps and symmetry constraints. | [Spectral structure](#b16) | [Sufficiency](#c07) |
| Polymer physics | Scaling laws and properties of abstract chain models. | [Scale dependence](#b14) | [Universal truth](#c01) |
| Electrochemistry | Conservation and transport relationships in specified models. | [Conservation](#b02) | [Invariance](#c09) |
| Chemical engineering | Mass balances, process stability and idealized transport guarantees. | [Conservation](#b02) | [Stability](#c11) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a15"></a>

### 15 · Earth, environmental and planetary sciences

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Geophysics | Properties of wave propagation and inverse models. | [Identifiability](#b19) | [Necessity](#c06) |
| Seismology | Identifiability and uncertainty of modeled seismic reconstructions. | [Identifiability](#b19) | [Approximation](#c15) |
| Meteorology | Stability and error properties of atmospheric models. | [Feedback](#b10) | [Stability](#c11) |
| Climate science | Consequences and sensitivity bounds of specified climate equations. | [Scale dependence](#b14) | [Approximation](#c15) |
| Oceanography | Mathematical properties of circulation and transport. | [Conservation](#b02) | [Universal truth](#c01) |
| Hydrology | Conservation, flow and resource constraints in watershed models. | [Conservation](#b02) | [Necessity](#c06) |
| Geodesy | Coordinate transformations and geometric measurement relationships. | [Transformation](#b28) | [Invariance](#c09) |
| Planetary science | Consequences of mathematical models of planetary dynamics. | [Recursion](#b04) | [Stability](#c11) |
| Geography and GIS | Spatial relationships, connectivity and geometric consistency. | [Topology](#b18) | [Invariance](#c09) |
| Environmental science | Resource budgets and consequences of specified environmental models. | [Resource constraints](#b24) | [Necessity](#c06) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a16"></a>

### 16 · Control, electrical and autonomous systems

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Control theory | Stability, controllability, observability and robustness. | [Feedback](#b10) | [Stability](#c11) |
| Cybernetics | Feedback, regulation and limitations of information-driven control. | [Feedback](#b10) | [Impossibility](#c04) |
| Electrical engineering | Circuit relationships and network properties. | [Conservation](#b02) | [Universal truth](#c01) |
| Electronic engineering | Component behavior under idealized electrical specifications. | [Composition](#b05) | [Composability](#c16) |
| Power systems | Network feasibility, stability and admissible operating regions. | [Equilibrium](#b08) | [Sufficiency](#c07) |
| Energy engineering | Efficiency limits, conservation and resource-allocation guarantees. | [Conservation](#b02) | [Optimality](#c08) |
| Telecommunications | Network capacity, scheduling and communication guarantees. | [Resource constraints](#b24) | [Complexity](#c13) |
| Robotics | Reachability, kinematics and formally specified motion constraints. | [Reachability](#b22) | [Construction](#c03) |
| Autonomous systems | Compliance with safety properties under modeled environmental assumptions. | [Reachability](#b22) | [Sufficiency](#c07) |
| Hybrid systems | Correctness of systems combining discrete decisions with continuous dynamics. | [Composition](#b05) | [Composability](#c16) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a17"></a>

### 17 · Mechanical, structural and physical engineering

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Mechanical engineering | Kinematic constraints, energy balances and mechanical invariants. | [Transformation](#b28) | [Invariance](#c09) |
| Civil engineering | Structural feasibility and network design properties. | [Resource constraints](#b24) | [Sufficiency](#c07) |
| Structural engineering | Load-response relationships under specified material and geometry models. | [Equilibrium](#b08) | [Stability](#c11) |
| Aerospace engineering | Flight dynamics and correctness of control algorithms. | [Feedback](#b10) | [Stability](#c11) |
| Transportation engineering | Traffic flow, scheduling and network capacity. | [Optimization](#b09) | [Optimality](#c08) |
| Railway engineering | Interlocking logic and route exclusivity. | [Reachability](#b22) | [Impossibility](#c04) |
| Marine engineering | Buoyancy, stability and idealized hydrodynamic properties. | [Equilibrium](#b08) | [Stability](#c11) |
| Architecture | Geometric feasibility, connectivity and encoded design requirements. | [Topology](#b18) | [Existence](#c02) |
| Manufacturing engineering | Assembly compatibility, tolerances and process sequencing. | [Composition](#b05) | [Sufficiency](#c07) |
| Computer-aided design | Geometric consistency and satisfaction of construction constraints. | [Representation](#b26) | [Equivalence](#c05) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a18"></a>

### 18 · Optimization, operations and computational science

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Mathematical optimization | Feasibility, global optimality and optimality gaps. | [Optimization](#b09) | [Optimality](#c08) |
| Linear programming | Duality, infeasibility and optimal solutions. | [Duality](#b03) | [Equivalence](#c05) |
| Convex optimization | Sufficient optimality conditions and convergence. | [Optimization](#b09) | [Sufficiency](#c07) |
| Operations research | Resource allocation and solutions to constrained decision problems. | [Resource constraints](#b24) | [Optimality](#c08) |
| Scheduling theory | Deadline feasibility and minimum completion times. | [Resource constraints](#b24) | [Optimality](#c08) |
| Supply chain science | Network flow, inventory and allocation relationships. | [Optimization](#b09) | [Optimality](#c08) |
| Queueing theory | Waiting-time distributions and stability conditions. | [Stochasticity](#b29) | [Probability](#c14) |
| Reliability engineering | Failure probabilities under specified component-dependence assumptions. | [Stochasticity](#b29) | [Probability](#c14) |
| Numerical analysis | Convergence, rounding error and rigorous approximation bounds. | [Scale dependence](#b14) | [Approximation](#c15) |
| Scientific computing | Correctness of numerical procedures and certified computational results. | [Error correction](#b21) | [Approximation](#c15) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a19"></a>

### 19 · Biology, evolution and living systems

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Theoretical biology | General properties of abstract models of living systems. | [Emergence](#b11) | [Existence](#c02) |
| Mathematical biology | Existence, stability and qualitative behavior of mathematical population models. | [Equilibrium](#b08) | [Stability](#c11) |
| Evolutionary theory | Consequences of specified selection, inheritance and population assumptions. | [Fixed points](#b23) | [Stability](#c11) |
| Population genetics | Mathematical relationships governing idealized inheritance distributions. | [Stochasticity](#b29) | [Probability](#c14) |
| Bioinformatics | Correctness of abstract sequence representations and information-theoretic statements. | [Representation](#b26) | [Equivalence](#c05) |
| Phylogenetics | Properties of tree metrics and reconstruction identifiability. | [Identifiability](#b19) | [Necessity](#c06) |
| Systems biology | Structural properties of abstract network and dynamical models. | [Feedback](#b10) | [Stability](#c11) |
| Ecology | Equilibria, coexistence and stability of idealized ecological systems. | [Equilibrium](#b08) | [Stability](#c11) |
| Conservation biology | Consequences of population and resource constraints in defined models. | [Resource constraints](#b24) | [Necessity](#c06) |
| Agricultural science | Allocation, sustainability and resource-efficiency bounds under explicit assumptions. | [Optimization](#b09) | [Optimality](#c08) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a20"></a>

### 20 · Neuroscience, cognition and healthcare

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Computational neuroscience | Properties of abstract neuron and network models. | [Emergence](#b11) | [Stability](#c11) |
| Cognitive science | Consequences of formal models of reasoning, learning and memory. | [Representation](#b26) | [Universal truth](#c01) |
| Mathematical psychology | Decision models, preference relationships and cognitive constraints. | [Order and hierarchy](#b30) | [Equivalence](#c05) |
| Psychometrics | Identifiability and mathematical properties of measurement models. | [Identifiability](#b19) | [Necessity](#c06) |
| Physiology | Properties of idealized regulatory and feedback systems. | [Feedback](#b10) | [Stability](#c11) |
| Biomedical engineering | Correctness of device control logic and measurement algorithms. | [Feedback](#b10) | [Invariance](#c09) |
| Medical imaging | Reconstruction guarantees, invertibility and error bounds. | [Identifiability](#b19) | [Approximation](#c15) |
| Medicine | Logical consistency and completeness of explicitly encoded decision rules. | [Order and hierarchy](#b30) | [Refutation](#c17) |
| Biostatistics | Statistical error guarantees and inferential properties of study designs. | [Stochasticity](#b29) | [Probability](#c14) |
| Pharmacometric modeling | Mathematical identifiability and behavior of specified compartment models. | [Identifiability](#b19) | [Sufficiency](#c07) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a21"></a>

### 21 · Economics, institutions and collective behavior

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Microeconomics | Equilibria and comparative consequences of preference and constraint models. | [Equilibrium](#b08) | [Existence](#c02) |
| Macroeconomics | Stability and implications of specified aggregate economic models. | [Fixed points](#b23) | [Stability](#c11) |
| Econometrics | Identification, estimator properties and statistical consistency. | [Identifiability](#b19) | [Necessity](#c06) |
| Game theory | Equilibria, strategic dominance and incentives. | [Equilibrium](#b08) | [Existence](#c02) |
| Mechanism design | Incentive compatibility and allocation guarantees. | [Feedback](#b10) | [Sufficiency](#c07) |
| Auction theory | Allocation, payment and strategic properties under specified rules. | [Optimization](#b09) | [Invariance](#c09) |
| Financial mathematics | Pricing relationships and no-arbitrage consequences within financial models. | [Stochasticity](#b29) | [Universal truth](#c01) |
| Actuarial science | Risk distributions and mathematical properties of insurance models. | [Stochasticity](#b29) | [Probability](#c14) |
| Social choice theory | Voting guarantees, fairness properties and impossibility theorems. | [Order and hierarchy](#b30) | [Impossibility](#c04) |
| Computational sociology | Information diffusion, collective behavior and network-model consequences. | [Emergence](#b11) | [Convergence](#c10) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a22"></a>

### 22 · Philosophy, language, law and the arts

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Formal philosophy | Validity and consequences of explicitly axiomatized philosophical arguments. | [Self-reference](#b15) | [Universal truth](#c01) |
| Epistemology | Relationships among knowledge, evidence, belief and uncertainty in formal models. | [Indistinguishability](#b27) | [Equivalence](#c05) |
| Ethics | Consistency, incompatibility and logical consequences of specified moral principles. | [Order and hierarchy](#b30) | [Refutation](#c17) |
| Legal theory | Consequences, contradictions and gaps in formally encoded rules. | [Order and hierarchy](#b30) | [Refutation](#c17) |
| Linguistics | Grammatical structures, derivations and formal semantic relationships. | [Recursion](#b04) | [Construction](#c03) |
| Music theory | Mathematical relationships among intervals, rhythms, tunings and transformations. | [Transformation](#b28) | [Invariance](#c09) |
| Visual arts | Symmetry, perspective, projection, proportion and geometric construction. | [Symmetry](#b01) | [Invariance](#c09) |
| History and chronology | Logical compatibility of dates, sequences and documented constraints. | [Order and hierarchy](#b30) | [Existence](#c02) |
| Archaeology | Spatial and chronological constraints implied by encoded observations. | [Topology](#b18) | [Sufficiency](#c07) |
| Recreational mathematics and games | Winning strategies, solvability, optimal play and impossibility results. | [Reachability](#b22) | [Construction](#c03) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="a23"></a>

### 23 · Further frontiers

| Discipline | Possible subject of a proof | Structural lead | Possible claim |
| --- | --- | --- | --- |
| Metamathematics | Mathematical properties of mathematical reasoning itself. | [Self-reference](#b15) | [Independence](#c18) |
| Higher category theory | Relationships between transformations at multiple levels of abstraction. | [Composition](#b05) | [Composability](#c16) |
| Homotopy type theory | Identity, equivalence and foundations of mathematical structure. | [Representation](#b26) | [Equivalence](#c05) |
| Noncommutative geometry | Geometric relationships expressed through noncommutative algebras. | [Spectral structure](#b16) | [Invariance](#c09) |
| Topos theory | Alternative mathematical universes and their internal logics. | [Order and hierarchy](#b30) | [Equivalence](#c05) |
| Computational geometry | Correctness of geometric algorithms and spatial decompositions. | [Optimization](#b09) | [Complexity](#c13) |
| Algebraic statistics | Polynomial constraints and identifiability in statistical models. | [Identifiability](#b19) | [Necessity](#c06) |
| Network science | Connectivity, robustness, centrality and diffusion properties. | [Topology](#b18) | [Stability](#c11) |
| Complex systems science | Emergent behavior implied by specified microscopic interaction rules. | [Emergence](#b11) | [Stability](#c11) |
| Artificial life | Properties of formally defined self-reproducing or evolving abstract systems. | [Recursion](#b04) | [Existence](#c02) |
| Cellular automata | Reachability, periodicity and computational universality. | [Reachability](#b22) | [Computability](#c12) |
| Percolation theory | Connectivity thresholds and probabilistic phase transitions. | [Phase transitions](#b12) | [Probability](#c14) |
| Chaos theory | Sensitive dependence, invariant measures and dynamical behavior. | [Invariance](#b06) | [Stability](#c11) |
| Renormalization theory | Fixed points and relationships between descriptions at different scales. | [Scale dependence](#b14) | [Convergence](#c10) |
| Non-equilibrium thermodynamics | Entropy production and transport inequalities in specified models. | [Entropy](#b07) | [Universal truth](#c01) |
| Quantum thermodynamics | Resource conversion limits and thermodynamic inequalities. | [Resource constraints](#b24) | [Necessity](#c06) |
| Quantum optics | Formal properties of light–matter interaction models. | [Symmetry](#b01) | [Universal truth](#c01) |
| Plasma physics | Stability and conservation properties of mathematical plasma models. | [Conservation](#b02) | [Stability](#c11) |
| Metrology | Measurement consistency, unit transformations and uncertainty propagation. | [Transformation](#b28) | [Invariance](#c09) |
| Mechanism kinematics | Degrees of freedom and geometric realization of linkages. | [Reachability](#b22) | [Existence](#c02) |
| Topology optimization | Optimality and feasibility under geometric constraints. | [Topology](#b18) | [Optimality](#c08) |
| Human–computer interaction | Reachability, consistency and accessibility of defined interface states. | [Reachability](#b22) | [Sufficiency](#c07) |
| Distributed ledger theory | State consistency and transaction invariants under specified consensus assumptions. | [Invariance](#b06) | [Invariance](#c09) |
| Accounting | Conservation of ledger balances and consistency of financial records. | [Conservation](#b02) | [Invariance](#c09) |
| Taxation | Consequences and internal consistency of encoded tax formulas. | [Order and hierarchy](#b30) | [Universal truth](#c01) |
| Contract theory | Relationships between contractual incentives and strategic behavior. | [Equilibrium](#b08) | [Sufficiency](#c07) |
| Political science | Representation, apportionment and institutional decision procedures. | [Order and hierarchy](#b30) | [Refutation](#c17) |
| Public administration | Eligibility and allocation properties of formally specified policies. | [Optimization](#b09) | [Sufficiency](#c07) |
| Demography | Consequences of population transition matrices and cohort models. | [Stochasticity](#b29) | [Convergence](#c10) |
| Education science | Prerequisite structures and properties of idealized learning models. | [Order and hierarchy](#b30) | [Necessity](#c06) |
| Philosophy of science | Logical relationships among theories, predictions and competing explanations. | [Causality](#b17) | [Refutation](#c17) |
| Deontic logic | Consistency of obligations, permissions and prohibitions. | [Order and hierarchy](#b30) | [Refutation](#c17) |
| Formal semantics | Compositional meaning and entailment between expressions. | [Composition](#b05) | [Composability](#c16) |
| Pragmatics | Consequences of formal communication and belief-update models. | [Feedback](#b10) | [Universal truth](#c01) |
| Phonology | Constraints and transformations within formal sound systems. | [Transformation](#b28) | [Invariance](#c09) |
| Genealogy | Consistency of family relationships and temporal constraints. | [Order and hierarchy](#b30) | [Existence](#c02) |
| Literary studies | Formal properties of narrative structures, meter and textual patterns. | [Recursion](#b04) | [Invariance](#c09) |
| Choreography | Spatial configurations, movement constraints and temporal coordination. | [Reachability](#b22) | [Construction](#c03) |
| Textile design | Combinatorial structures, periodicity and weaving constraints. | [Symmetry](#b01) | [Invariance](#c09) |
| Sports science | Tournament structures, scoring systems and mathematically optimal strategies. | [Optimization](#b09) | [Optimality](#c08) |

[Groups](#map-a) · [Structures](#map-b) · [Formal frontier](#map-c)

<a id="map-b"></a>

## Map B · Shared structures

Choose a mathematical question before comparing the vocabulary. The same word can stand for different objects. Follow the group numbers to inspect candidate instances. A correspondence has to preserve what the intended conclusion needs.

<a id="b01"></a>

### Symmetry

Which transformations leave the relevant relations unchanged?

Domain groups [02](#a02) · [03](#a03) · [04](#a04) · [11](#a11) · [12](#a12) · [14](#a14) · [22](#a22) · [23](#a23) · [Check the frontier](#map-c)

<a id="b02"></a>

### Conservation

What quantity passes through each step without being created or lost?

Domain groups [04](#a04) · [11](#a11) · [13](#a13) · [14](#a14) · [15](#a15) · [16](#a16) · [23](#a23) · [Check the frontier](#map-c)

<a id="b03"></a>

### Duality

Can a question be translated into a dual one and its answer brought back?

Domain groups [04](#a04) · [05](#a05) · [13](#a13) · [18](#a18) · [Check the frontier](#map-c)

<a id="b04"></a>

### Recursion

Does solving smaller instances settle the original one?

Domain groups [01](#a01) · [03](#a03) · [07](#a07) · [10](#a10) · [15](#a15) · [22](#a22) · [23](#a23) · [Check the frontier](#map-c)

<a id="b05"></a>

### Composition

What remains true when separately understood pieces are joined?

Domain groups [01](#a01) · [02](#a02) · [07](#a07) · [08](#a08) · [12](#a12) · [16](#a16) · [17](#a17) · [23](#a23) · [Check the frontier](#map-c)

<a id="b06"></a>

### Invariance

Which property survives a change of description or evolution?

Domain groups [02](#a02) · [03](#a03) · [04](#a04) · [07](#a07) · [08](#a08) · [10](#a10) · [13](#a13) · [23](#a23) · [Check the frontier](#map-c)

<a id="b07"></a>

### Entropy

What does a specified uncertainty measure bound, and under what distribution?

Domain groups [09](#a09) · [11](#a11) · [12](#a12) · [23](#a23) · [Check the frontier](#map-c)

<a id="b08"></a>

### Equilibrium

Which states balance competing effects, and when do they exist?

Domain groups [10](#a10) · [12](#a12) · [13](#a13) · [14](#a14) · [16](#a16) · [17](#a17) · [19](#a19) · [21](#a21) · [23](#a23) · [Check the frontier](#map-c)

<a id="b09"></a>

### Optimization

Can a feasible witness and a matching bound certify the best possible outcome?

Domain groups [03](#a03) · [06](#a06) · [10](#a10) · [17](#a17) · [18](#a18) · [19](#a19) · [21](#a21) · [23](#a23) · [Check the frontier](#map-c)

<a id="b10"></a>

### Feedback

How does a response to earlier outputs alter future behavior?

Domain groups [05](#a05) · [10](#a10) · [15](#a15) · [16](#a16) · [17](#a17) · [19](#a19) · [20](#a20) · [21](#a21) · [23](#a23) · [Check the frontier](#map-c)

<a id="b11"></a>

### Emergence

Which collective property follows from the local rules?

Domain groups [19](#a19) · [20](#a20) · [21](#a21) · [23](#a23) · [Check the frontier](#map-c)

<a id="b12"></a>

### Phase transitions

Where does a change in a parameter force a qualitative change in a defined limit?

Domain groups [11](#a11) · [12](#a12) · [23](#a23) · [Check the frontier](#map-c)

<a id="b13"></a>

### Universality

What is the largest class for which the same useful conclusion follows?

Domain groups [02](#a02) · [10](#a10) · [12](#a12) · [Check the frontier](#map-c)

<a id="b14"></a>

### Scale dependence

What survives a change of resolution?

Domain groups [03](#a03) · [13](#a13) · [14](#a14) · [15](#a15) · [18](#a18) · [23](#a23) · [Check the frontier](#map-c)

<a id="b15"></a>

### Self-reference

What happens when a system can represent or reason about itself?

Domain groups [01](#a01) · [07](#a07) · [22](#a22) · [23](#a23) · [Check the frontier](#map-c)

<a id="b16"></a>

### Spectral structure

Which modes or eigenvalues constrain behavior?

Domain groups [05](#a05) · [09](#a09) · [11](#a11) · [12](#a12) · [14](#a14) · [23](#a23) · [Check the frontier](#map-c)

<a id="b17"></a>

### Causality

Which conclusions survive a specified intervention or causal ordering?

Domain groups [06](#a06) · [13](#a13) · [23](#a23) · [Check the frontier](#map-c)

<a id="b18"></a>

### Topology

What survives continuous deformation or depends only on connectivity?

Domain groups [03](#a03) · [04](#a04) · [15](#a15) · [17](#a17) · [22](#a22) · [23](#a23) · [Check the frontier](#map-c)

<a id="b19"></a>

### Identifiability

Can different hidden states produce the same observable but require different answers?

Domain groups [06](#a06) · [09](#a09) · [13](#a13) · [15](#a15) · [19](#a19) · [20](#a20) · [21](#a21) · [23](#a23) · [Check the frontier](#map-c)

<a id="b20"></a>

### Information loss

Which distinctions disappear under a summary, and can the required answer be recovered?

Domain groups [07](#a07) · [08](#a08) · [09](#a09) · [Check the frontier](#map-c)

<a id="b21"></a>

### Error correction

What perturbations can a decoder detect or reverse?

Domain groups [09](#a09) · [12](#a12) · [18](#a18) · [Check the frontier](#map-c)

<a id="b22"></a>

### Reachability

Is there a permitted sequence of steps from one state to another?

Domain groups [01](#a01) · [08](#a08) · [10](#a10) · [13](#a13) · [16](#a16) · [17](#a17) · [22](#a22) · [23](#a23) · [Check the frontier](#map-c)

<a id="b23"></a>

### Fixed points

When must an operation leave some input unchanged?

Domain groups [02](#a02) · [05](#a05) · [19](#a19) · [21](#a21) · [Check the frontier](#map-c)

<a id="b24"></a>

### Resource constraints

What becomes possible under an explicit bound on time, space or material?

Domain groups [07](#a07) · [09](#a09) · [15](#a15) · [16](#a16) · [17](#a17) · [18](#a18) · [19](#a19) · [23](#a23) · [Check the frontier](#map-c)

<a id="b25"></a>

### Local-to-global structure

When can compatible local solutions be joined into a global one?

Domain groups [03](#a03) · [05](#a05) · [08](#a08) · [11](#a11) · [Check the frontier](#map-c)

<a id="b26"></a>

### Representation

Which facts are preserved by an encoding and its interpretation?

Domain groups [01](#a01) · [02](#a02) · [04](#a04) · [08](#a08) · [09](#a09) · [10](#a10) · [14](#a14) · [17](#a17) · [19](#a19) · [20](#a20) · [23](#a23) · [Check the frontier](#map-c)

<a id="b27"></a>

### Indistinguishability

Can two states agree on every available observation while requiring different decisions?

Domain groups [01](#a01) · [07](#a07) · [09](#a09) · [12](#a12) · [22](#a22) · [Check the frontier](#map-c)

<a id="b28"></a>

### Transformation

What evidence transports a result through a change of variables or representation?

Domain groups [01](#a01) · [02](#a02) · [04](#a04) · [05](#a05) · [06](#a06) · [08](#a08) · [11](#a11) · [15](#a15) · [17](#a17) · [22](#a22) · [23](#a23) · [Check the frontier](#map-c)

<a id="b29"></a>

### Stochasticity

What probability law or bound follows from the specified random choices?

Domain groups [05](#a05) · [06](#a06) · [10](#a10) · [18](#a18) · [19](#a19) · [20](#a20) · [21](#a21) · [23](#a23) · [Check the frontier](#map-c)

<a id="b30"></a>

### Order and hierarchy

Which outcomes are forced by precedence, inclusion or ranking?

Domain groups [01](#a01) · [03](#a03) · [05](#a05) · [20](#a20) · [21](#a21) · [22](#a22) · [23](#a23) · [Check the frontier](#map-c)

<a id="map-c"></a>

## Map C · Formal frontier

A form of claim is a way to phrase a question. Its status depends on the actual judgment, theory and available evidence. Start by naming the objects, definitions, assumptions, proposition and expected justification. Then look for the exact missing proof and the applications that depend on it. The descriptions below can coexist across different judgments, scopes and uses. Follow the [separate dimensions](discovery-charter.md#the-frontier-is-a-graph-of-obligations) when recording real work.

| What can be said | Evidence to inspect |
| --- | --- |
| Proposed | A candidate question awaits a precise formal statement. This is the status of the suggestions in this survey. |
| Open | An exact target remains unresolved in this investigation. A search miss says nothing about its status elsewhere. |
| Conditional | An implication has a proof. The application still needs its named premises. |
| Proved | A replayable derivation establishes the stated judgment under declared foundations. Check the receiving use separately. |
| Refuted | A derivation of the negation or a checked counterexample rules out the precise claim. |

Track failed attempts, expired permissions and withdrawn or superseded evidence separately. A timeout proves no impossibility. If one supporting route disappears, recheck remaining derivations and reopen only affected uses. A proof about a model does not establish empirical adequacy or settle a value judgment.

### Forms of judgment

Choose a form below to return to possible domains and their structural leads.

<a id="c01"></a>

#### Universal truth

A property holds for every object satisfying specified conditions.

Domain groups [01](#a01) · [02](#a02) · [03](#a03) · [05](#a05) · [06](#a06) · [11](#a11) · [12](#a12) · [13](#a13) · [14](#a14) · [15](#a15) · [16](#a16) · [20](#a20) · [21](#a21) · [22](#a22) · [23](#a23) · [Look for a structure](#map-b)

<a id="c02"></a>

#### Existence

An object satisfying certain requirements exists.

Domain groups [02](#a02) · [03](#a03) · [05](#a05) · [10](#a10) · [11](#a11) · [12](#a12) · [13](#a13) · [17](#a17) · [19](#a19) · [21](#a21) · [22](#a22) · [23](#a23) · [Look for a structure](#map-b)

<a id="c03"></a>

#### Construction

A particular object can be constructed and satisfies its specification.

Domain groups [01](#a01) · [03](#a03) · [13](#a13) · [16](#a16) · [22](#a22) · [23](#a23) · [Look for a structure](#map-b)

<a id="c04"></a>

#### Impossibility

No admissible object or process can satisfy certain requirements.

Domain groups [07](#a07) · [08](#a08) · [12](#a12) · [16](#a16) · [17](#a17) · [21](#a21) · [Look for a structure](#map-b)

<a id="c05"></a>

#### Equivalence

Two apparently different formulations express the same structure or behavior.

Domain groups [01](#a01) · [02](#a02) · [03](#a03) · [04](#a04) · [05](#a05) · [07](#a07) · [08](#a08) · [09](#a09) · [10](#a10) · [11](#a11) · [13](#a13) · [14](#a14) · [17](#a17) · [18](#a18) · [19](#a19) · [20](#a20) · [22](#a22) · [23](#a23) · [Look for a structure](#map-b)

<a id="c06"></a>

#### Necessity

A condition must hold for a result to be possible.

Domain groups [01](#a01) · [04](#a04) · [06](#a06) · [09](#a09) · [12](#a12) · [13](#a13) · [15](#a15) · [19](#a19) · [20](#a20) · [21](#a21) · [23](#a23) · [Look for a structure](#map-b)

<a id="c07"></a>

#### Sufficiency

A condition guarantees a particular result.

Domain groups [01](#a01) · [03](#a03) · [06](#a06) · [08](#a08) · [09](#a09) · [10](#a10) · [12](#a12) · [14](#a14) · [16](#a16) · [17](#a17) · [18](#a18) · [20](#a20) · [21](#a21) · [22](#a22) · [23](#a23) · [Look for a structure](#map-b)

<a id="c08"></a>

#### Optimality

No admissible alternative achieves a better outcome.

Domain groups [03](#a03) · [06](#a06) · [09](#a09) · [10](#a10) · [16](#a16) · [17](#a17) · [18](#a18) · [19](#a19) · [23](#a23) · [Look for a structure](#map-b)

<a id="c09"></a>

#### Invariance

Some property survives a class of transformations.

Domain groups [02](#a02) · [03](#a03) · [04](#a04) · [05](#a05) · [07](#a07) · [08](#a08) · [11](#a11) · [12](#a12) · [13](#a13) · [14](#a14) · [15](#a15) · [17](#a17) · [20](#a20) · [21](#a21) · [22](#a22) · [23](#a23) · [Look for a structure](#map-b)

<a id="c10"></a>

#### Convergence

A process approaches a specified limit.

Domain groups [01](#a01) · [05](#a05) · [10](#a10) · [11](#a11) · [12](#a12) · [13](#a13) · [21](#a21) · [23](#a23) · [Look for a structure](#map-b)

<a id="c11"></a>

#### Stability

Perturbations remain controlled under specified conditions.

Domain groups [05](#a05) · [08](#a08) · [10](#a10) · [11](#a11) · [13](#a13) · [14](#a14) · [15](#a15) · [16](#a16) · [17](#a17) · [19](#a19) · [20](#a20) · [21](#a21) · [23](#a23) · [Look for a structure](#map-b)

<a id="c12"></a>

#### Computability

A problem can be solved algorithmically.

Domain groups [07](#a07) · [23](#a23) · [Look for a structure](#map-b)

<a id="c13"></a>

#### Complexity

A computation requires at most or at least specified resources.

Domain groups [07](#a07) · [09](#a09) · [10](#a10) · [16](#a16) · [23](#a23) · [Look for a structure](#map-b)

<a id="c14"></a>

#### Probability

An event has a specified probability or rigorous probability bound under a model.

Domain groups [06](#a06) · [12](#a12) · [18](#a18) · [19](#a19) · [20](#a20) · [21](#a21) · [23](#a23) · [Look for a structure](#map-b)

<a id="c15"></a>

#### Approximation

A computed result differs from the exact answer by at most a specified amount.

Domain groups [03](#a03) · [06](#a06) · [10](#a10) · [14](#a14) · [15](#a15) · [18](#a18) · [20](#a20) · [Look for a structure](#map-b)

<a id="c16"></a>

#### Composability

Independently established results remain valid when combined under compatible assumptions.

Domain groups [01](#a01) · [02](#a02) · [07](#a07) · [08](#a08) · [09](#a09) · [12](#a12) · [16](#a16) · [23](#a23) · [Look for a structure](#map-b)

<a id="c17"></a>

#### Refutation

A proposed universal claim fails, demonstrated by a verified counterexample.

Domain groups [08](#a08) · [20](#a20) · [22](#a22) · [23](#a23) · [Look for a structure](#map-b)

<a id="c18"></a>

#### Independence

A proposition cannot be derived or refuted within a specified formal theory, given suitable metatheoretic assumptions.

Domain groups [01](#a01) · [23](#a23) · [Look for a structure](#map-b)

[Return to the charter](discovery-charter.md) · [Review the joint milestone](../ROADMAP.md#first-milestone-across-all-three-components)

## Structural vocabulary

The [charter](discovery-charter.md#the-common-grammar) fixes the standard for formal judgments. This section supplies *candidates* for the concepts, structures and operations that might organize them. An agent can question any grouping or introduce a better one. The same name in two fields may denote different mathematics.

Work in either direction along the following sequence. Start with a formal judgment, introduce relationships, construct objects, state structures and their laws, propose principles, interpret them in theories and derive specialized consequences. Or start with a consequence, compare it with others and conjecture the structure that explains the family. Only a checked derivation licenses the return trip.

### Logical vocabulary

For each calculus record which notions are primitive, which are derived and what justifies each operation. The list is a guide to what should be expressible. It does not add trusted rules.

| Concept | Question for the representation |
| --- | --- |
| Type | Classify admissible objects |
| Term | Represent a particular object |
| Proposition | State a precise claim |
| Proof | Supply a checkable justification of a proposition |
| Identity | Express equality and specify its elimination rules |
| Function | A transformation between objects |
| Dependent type | A specification whose meaning depends on another object |
| Composition | Combining transformations and derivations |
| Substitution | Replacing variables with valid instances |
| Product | Combining information |
| Sum | Representing alternatives |
| Quantification | Generality and existence |
| Induction | Establishing properties across generated structures |
| Recursion | Constructing objects and computations systematically |
| Universe | Organizing types and theories at different logical levels |

### Questions for structural discovery

Use these questions to compare domain theories even when no names match. A useful addition supplies a precise definition, examples, scope and a test that distinguishes it from earlier candidates.

| Concept | Question |
| --- | --- |
| Existence | What objects satisfy these conditions? |
| Identity | When are two things the same? |
| Distinction | What makes two things distinguishable? |
| Relation | How are objects connected? |
| Transformation | How can one object become another? |
| Composition | How do transformations combine? |
| Order | Which objects precede, contain or constrain others? |
| Equivalence | When can objects substitute for one another? |
| Symmetry | Which transformations preserve structure? |
| Invariance | What remains unchanged under transformation? |
| Constraint | Which possibilities are permitted? |
| Interaction | How do components influence one another? |
| Observation | What information is accessible about an object? |
| Representation | How can an object be encoded in another structure? |
| Abstraction | Which distinctions can safely be forgotten? |
| Refinement | Which additional distinctions recover lost information? |
| Iteration | What happens under repeated composition? |
| Locality | Which relationships depend on nearby structure? |
| Scale | What changes under alternative resolutions? |
| Boundary | Where does a property cease to hold? |
| Measure | How can magnitude or extent be assigned? |
| Uncertainty | How are alternative possibilities weighted? |
| Resource | What is consumed or preserved by an operation? |
| Optimization | Which admissible object best satisfies a criterion? |

### Structures to investigate

A search label introduces a possibility. To reason with one, state its objects, operations, relations and laws. Supply an instance and its obligations. Keep transformations and separating examples available to challenge later uses.

| Candidate | What to formalize | Places to look |
| --- | --- | --- |
| Sets and types | Collections and classification | Every formal discipline |
| Relations | Associations and compatibility | Logic, databases, networks |
| Graphs | Connectivity | Biology, computation, infrastructure |
| Hypergraphs | Higher-order interactions | Logic, engineering, collective systems |
| Partial orders | Dependency and comparison | Computation, economics, causality |
| Lattices | Combining and intersecting information | Logic, optimization, program analysis |
| Monoids | Associative composition | Computation, physics, language |
| Groups | Reversible symmetry | Geometry, physics, chemistry |
| Rings and fields | Algebraic operations | Mathematics, physical models |
| Semirings | Generalized aggregation and composition | Networks, optimization, automata |
| Vector spaces | Linear combinations | Physics, engineering, learning |
| Tensors | Multilinear relationships | Geometry, quantum theory, computation |
| Categories | Objects and composable transformations | Mathematical theories broadly |
| Functors | Structure-preserving translations | Interoperability between theories |
| Natural transformations | Coherent relationships between translations | Mathematics, programming languages |
| Operads | Composition of many interacting components | Networks, systems, algebra |
| Topological spaces | Continuity and neighborhood | Analysis, geometry, physical systems |
| Metric spaces | Distance and approximation | Learning, geometry, analysis |
| Manifolds | Local and global geometric structure | Mechanics, relativity, robotics |
| Measure spaces | Quantification of collections | Probability, integration, statistical physics |
| Probability spaces | Weighted possibilities | Inference, learning, stochastic systems |
| Dynamical systems | Evolution under rules | Physics, cognition, economics |
| Coalgebras | Observable behavior and state evolution | Automata, computation, control |
| Sheaves | Compatibility of local information | Geometry, contextuality, distributed systems |
| Logical theories | Consequences of explicit assumptions | Every axiomatizable discipline |

### Interoperability

The following categorical concepts suggest questions about transformations. Use them only where the objects, maps and laws have been specified. For example, ask whether two routes agree naturally across an entire family. Agreement on selected inputs leaves that question open. This is a research program. It makes no single mathematical language mandatory for every project.

| Concept | Possible role |
| --- | --- |
| Object | A formal structure, theory or problem |
| Morphism | A transformation satisfying the declared preservation laws |
| Composition | Chain compatible maps with evidence for their joint effect |
| Identity | A map that leaves the selected object unchanged |
| Isomorphism | A reversible structural correspondence |
| Functor | A systematic translation between categories |
| Natural transformation | A coherent relationship between translations |
| Universal property | A construction characterized by its relationships |
| Adjunction | A precise correspondence between two kinds of construction |
| Limit | A universal compatible cone for a specified diagram |
| Colimit | A universal compatible cocone for a specified diagram |
| Monoidal category | A composition operation with unit and coherence laws |

### Ways to invent a concept

Choose an operation because it could answer an outstanding question. Compare its output to the direct route. A recurring failure can motivate an abstraction. An explicit counterexample can show exactly what must be repaired.

| Operation | What to attempt |
| --- | --- |
| Anti-unification | Extract a common general expression from different examples |
| Theory intersection | Identify shared definitions and laws across theories |
| Assumption minimization | Remove hypotheses while preserving the conclusion |
| Representation search | Find coordinates or encodings that simplify a problem |
| Symmetry discovery | Find transformations preserving relevant properties |
| Invariant discovery | Identify quantities unchanged under operations |
| Quotient construction | Eliminate irrelevant distinctions |
| Dualization | Reverse relationships to generate corresponding results |
| Generalization | Replace fixed objects with parameterized structures |
| Categorification | Investigate richer structures underlying existing relationships |
| Factorization | Decompose complicated transformations into simpler ones |
| Universal construction | Characterize an object through its mapping properties |
| Boundary discovery | Determine the exact conditions under which a theorem fails |
| Counterexample minimization | Find a smaller obstruction and specify the order before claiming minimality |
| Completion | Introduce missing objects or operations that recover desired properties |
| Axiom synthesis | Conjecture sufficient hypotheses for a family of structures. Establish instances and necessity separately |
| Proof abstraction | Extract reusable reasoning patterns from existing derivations |
| Method synthesis | Construct new algorithms or proof procedures |

### Research functions

These functions describe work a team may need. Choose roles for the problem and verify which skills are available. A controller can assign more than one function to one person or agent while preserving independent checks where required. Access and execution remain subject to the local mandate.

| Function | Intellectual responsibility |
| --- | --- |
| Cartographers | Discover and organize formalizable knowledge |
| Formalizers | Translate concepts into precise mathematical definitions |
| Structural analysts | Identify operations, invariants, symmetries and relationships |
| Abstraction agents | Extract common structures from specialized results |
| Analogy agents | Search distant disciplines for structurally similar problems |
| Correspondence agents | Construct explicit mathematical translations |
| Conjecture agents | Propose new general principles |
| Counterexample agents | Seek minimal witnesses that defeat proposed claims |
| Proof architects | Decompose difficult questions into sufficient obligations |
| Theorem provers | Produce machine-checkable derivations |
| Generalization agents | Remove unnecessary assumptions and restrictions |
| Specialization agents | Apply abstract results to concrete domains |
| Composition agents | Combine existing proofs into new conclusions |
| Foundation agents | Discover new definitions, abstractions and mathematical languages |
| Verification agents | Independently check results and assumptions |
| Frontier agents | Identify high-value unresolved obligations |
| Integration agents | Reconcile dependencies and preserve verified knowledge |
| Metaresearch agents | Study and improve the discovery process itself |

### Evaluating discoveries

Use these dimensions separately. A proposal can rank highly on an expected benefit and still fail. Verify downstream consequences before reporting a gain. Include definitions, witnesses, adapters, proofs and the cost of recovering answers. Preserve weaker and stronger results when they serve different recipients.

| Dimension | What to compare |
| --- | --- |
| Generality | Breadth of admissible mathematical instances |
| Unification | Previously separate theories connected |
| Explanatory compression | Independent results recoverable from a smaller shared theory |
| Assumption reduction | Premises eliminated through stronger mathematics |
| Frontier expansion | Previously unresolved questions made solvable |
| Transferability | Successful applications in structurally different settings |
| Composability | Ability to participate in further derivations |
| Constructiveness | Availability of usable witnesses or algorithms |
| Robustness | Survival under perturbations or changed assumptions |
| Foundational economy | Additional trusted assumptions required |
| Novelty | Difference from established prior knowledge |
| Discovery leverage | Additional independently valuable discoveries enabled |

[Back to the three maps](discovery-charter.md#three-maps-of-the-same-knowledge) · [Work order](../ROADMAP.md#development-order)
