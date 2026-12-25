# Formal capabilities

An agent can propose a term, a program or a counterexample. The consumer decides what would count as an answer. This library lets that consumer reconstruct the answer in Lean, use it as a premise, and keep track of the questions still open.

## Replay

Run from a trusted checkout with Python 3.10 or later, Elan and the indicated toolchain installed. The first command compiles the public modules and their five providers under Lean 4.37.1. It uses a fresh directory and asks `leanchecker` to replay each compiled module. The next two commands exercise the actual reservation adapter and command line independently.

```sh
python3 -IB examples/verification/capability/check.py
python3 -IB skills/engineering-mode/scripts/check_reservations.py
python3 -B -m unittest discover -s tests -p test_reservation_service.py
```

A successful first command prints JSON with the Lean build and 12 module digests. An empty `clients` object means no external clients were requested. The [protected target checker](../../../docs/target-replay.md) separately checks the public declarations, their elaborated shapes, allowed axioms and import digests. The local command is for replay in a trusted checkout. It does not sandbox Lean.

To replay the [Epistemic Engine clients](Interop.md), supply the locally held, pinned sources and Lean 4.37.1. Set `PHASE_FOUR` to the file and `TRANSFER` to the directory containing `Trees.lean` and `Compose.lean`.

```sh
python3 -IB examples/verification/capability/check.py \
  --engine "$PHASE_FOUR" --transfer "$TRANSFER"
```

Either flag works alone. Both together also check the joint application, for 18 modules and eight axiom observations. [check.py](check.py) pins the compiler commits, three providers and three client modules. It reads the client source from the named Lean blocks in [Interop.md](Interop.md). A mismatch stops the run before compilation. Review new snapshots against the same claims before updating the pins. No external engine source, local catalog or build cache is distributed here.

## Declare a capability

Choose the smallest judgment the consumer needs.

| Consumer needs | Interface | Obligation |
|---|---|---|
| A result for every admissible input | [Spec.Method](Capability.lean) | Give an output and prove its postcondition at that exact input. |
| A way to try a problem | [Spec.Search](Capability.lean) | Supply a checked answer on success. Absence leaves the problem open. |
| Work from an untrusted solver | [Spec.Checker](Capability.lean) | Prove that acceptance of its witness implies the postcondition. A rejected witness says nothing about other witnesses. |
| An existing declaration | [Kernel.Declaration](Receiver.lean) | Supply a term, its target and the actual typing derivation in the receiving context. |
| A dependent question | [Binding.Question](Binding.lean) | Establish formation at a specific universe. Discharge a hypothesis by abstraction or instantiate it by checked substitution. |
| A reusable inference | [Rule](Capability.lean) | Name every premise and give a function that assembles their evidence into evidence for the conclusion. |

For example, this complete consumer can be checked in a directory containing the compiled public modules.

```lean
import Controls
open NyeStack NyeStack.Controls

example : composed.replay current.view 12 = some 12 := nested
example : arithmetic.has 0 12 12 := (Kernel.Recipe.sound nested).valid
example : (current.run (usingKey arg)).isSome = false := nextUse.2.1
```

The small algebra in [Controls.lean](Controls.lean) makes the expected results easy to inspect. In the Engine client the term is a dependent application and the receiver decides conversion. The trusted caller must pin the question, catalog, allowed keys and intended interpretation. A key is a library, revision and slot within a catalog. Numbers alone cannot authenticate artifacts or identify a global namespace.

## Apply and compose

1. Register a proved declaration under a fresh key using [extend](Applications.lean). Reusing an occupied key fails. A successful recipe remains successful after a fresh extension. An earlier failure may change.
2. Supply a consumer-owned request. Its view filters every leaf by the current permission predicate. `Request.authorized` proves that every reference used by a successful recipe was allowed and present. This predicate controls proof inputs only.
3. Build a tree of references and applications. Replay checks the function, argument and result at the consumer's goal. `Recipe.exact` characterizes success for that tree. `application_iff` also binds the exact claimed term. Neither theorem promises discovery of every proof.
4. Reuse a checked answer through `declare` or `publish`. A transport must preserve the typing judgment even under open hypotheses. To infer absence at a new destination, provide reflection of inhabitation or transfer a checked refutation into a consistent context.
5. For a reduction, translate each request backwards and recover its answer forwards. `thenDo` has identity and associativity laws. For a dependent second task, use `Join` so the second question depends on the first actual answer. For a family of rules, `Rule.plug` requires each conclusion to fit its port and exposes the remaining ports.

The [binding interface](Binding.lean) separates substitution in an open proof from applying an abstracted proof. Dependent pairs preserve the same witness in both components. Equality of computations, independent effects, resource bounds and coherence of different routes require additional laws whenever a caller relies on them.

## One method in three domains

Suppose two allowed states agree on what an observer kept and disagree on what it needs to recover. No deterministic function of that observation can recover the answer on the whole domain. [Pilot.lean](Pilot.lean) proves this once and checks three applications.

| Observation | Witness against sufficiency | Checked repair |
|---|---|---|
| Visible row | An absent key and a deletion at revision 2 react differently to a late revision 1. | Retain the maximum revision for this key and resume any event suffix. |
| Number of ones | On a four-site copying ring, one of four updates takes 0011 to one remaining one. Two of four do so for 0101. | Distinguish adjacent and alternating pairs. Check transition multiplicities and event labels on all 16 states, then preserve finite hitting counts at every horizon. |
| Three velocity moments | The same counts and sums of 10, 0 and 40 allow cubic sums of 0 and 120. | Restrict velocities to ±2. The cubic sum is four times the linear sum. The previous witness fails the new domain check. |

These are retrospective examples. A new scientific application must supply its own state space, quantifiers, observable and evidence of model adequacy. A proof about a model alone does not establish a physical observation.

## The software boundary

[Reservation.lean](Reservation.lean) connects a decoded order to [Batch.run](../formal/Batch.lean), proves uniqueness and boundedness, and checks exhaustion, reversed operands and a sum above the unsigned limit. In the model, a successful atomic commit conserves the balance and rules out another commit at the same epoch. The model assumes serialization and the decoded domain.

The [adapter oracle](../../../skills/engineering-mode/scripts/check_reservations.py) compares the Python operation with exact integer arithmetic and reads back a two-writer transaction. The [command tests](../../../tests/test_reservation_service.py) exercise malformed JSON values, retries and durable effects. These finite checks leave parser refinement, SQLite atomicity and the deployed service outside the Lean theorem. Neither a proof nor a receipt authorizes a real write.

## Extending the library

Start with a frozen receiver and a close invalid case. Keep the first successful application and rejection as regression tests. Generalize only the common inference, then replay both against the original receiver. Evaluate discovery on independently chosen new questions. The automatic gate can reject changed obligations or extra axioms. It cannot decide that a research question is well chosen or grant its own policy change. See [capability registration](../../../docs/capabilities.md) and [the target review process](../../../docs/target-replay.md).
