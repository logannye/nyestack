# Transfer a law between models

Ask what an observation must preserve. A change to the vocabulary, state, time unit, population or boundary condition can change the claim. The [table](proof-models.json) identifies a law, a receiving application and a rejected inference for each question.

## What a balanced reading can hide

Consider a chain on three states. Each state has probability one third. It moves clockwise with probability three quarters and counterclockwise with probability one quarter. The mass passing from the first to the second state is 3/12. The reverse flow is 1/12. The difference is 1/6.

Now merge the second and third states into one label. The mass crossing the new boundary is 4/12 in each direction. The [binary balance theorem](FlowImage.lean) proves that this equality holds for **every** binary labeling of a stationary pair law. A balanced readout leaves the original current undetermined. Use the ordered microscopic pairs to decide reversibility.

The [earlier ring example](systems.md) asks how quickly a configuration can reach agreement. A rotation preserves the vote count. A [six-row census](proof-models.json) (`orbit-census`) reconstructs all sixteen labeled words exactly once with weights 1, 4, 4, 2, 4 and 1. A question about a marked site needs more information.

```sh
LIB=skills/engineering-mode/scripts/proof_library.py
python3 -IB "$LIB" find --guide analyze-nonequilibrium-systems
python3 -IB "$LIB" show hidden-flow orbit-census guarded-map --sources
```

Follow the [pinned replay instructions](foundations.md#inspect-and-replay) before using an entry. A receiver still needs to supply the correspondence, every assumption and the evidence for its own project.

## Choose a claim

| Question | Library key | Check before reuse |
|---|---|---|
| [Can the rule cross a language boundary?](ConditionalMap.lean) | `guarded-map` | Translate the conclusion, recover every premise in the source model and prove that the receiving guard suffices. Two successive rules keep both guards. Claims and models can occupy different universes. |
| [Does a quotient assignment descend?](CyclicMap.lean) | `cyclic-map` | For modulus four to six, multiplier three works and multiplier one fails on equivalent representatives. |
| [Can each invariant component be recovered?](Projectors.lean) | `invariant-sum` | Check the idempotents, their pairwise products, their sum and their action on each generator. The coordinate swap splits into the two displayed lines over three residues. Over two residues those lines coincide. |
| [Does the energy decrease under switches?](Switching.lean) | `common-energy` | Each map must satisfy the bound for the same energy. Two maps with different energies can each square to zero and together multiply one coordinate by four. |
| [Can cell balances be combined?](FaceBalance.lean) | `mesh-balance` | Reuse each directed interior face on both neighboring cells. A zero exterior residual can hide two opposite defects. |
| [What is the sharp error on a constrained box?](MassBox.lean) | `mass-discrepancy` | Supply a cap on each subset and one feasible maximizer. At 20 ticks of total mass the example attains an absolute difference sum of 8 ticks. Each tick is half a mass unit, so the maximum half-L1 difference is 2 mass units. |
| [Do affine fields share a potential?](Potential.lean) | `potential` | Use the two mixed coefficients in shifted coordinates. A quadratic perturbation can leave both end nodes unchanged. Physical validity and behavior across patches require separate arguments. |
| [Can a segment be split?](Slab.lean) | `layer-transfer` | Carry the first scale into the second source. The incoming intensity 10 yields numerator 10 at zero and one half-transmission layer. The denominators are 1 and 2. |
| [Will a target ever be reached?](Ever.lean) | `ever` | Stop the kernel at the target and discharge the vanishing remainder. In the example one of four tickets retries, two succeed and one fails permanently. The supremum over deadlines is 2/3. |
| [Can the sampler reach every sector?](Sectors.lean) | `sectors` | Prove both label preservation and paths within each label. An exact stationary law and an agreeing energy mean can coexist with an inaccessible half of the support. |
| [Does changing the clock preserve first passage?](RaceClock.lean) | `race-clock` | Match initial law, marks, unique winners, jumps and every positive rate. The proof covers finite tapes on exact ticks and distinguishes an immediate hit from a missing hit. |
| [Can an imposed policy arise without intervention?](NativePolicy.lean) | `native-policy` | Include memory and topology. Compare on a common prefix. The first extra hold changes the joint state at tick two. |
| [What changed between generations?](Lineage.lean) | `lineage` | Retain the entire initial census and one valid link per child. The means 5, 4 and 1 give changes of −1 between parents and −3 within families. |
| [When do response policies diverge?](Disclosure.lean) | `disclosure` | Start both policies at the same rule. Keep displayed and audited denominators separate. A missing audit leaves the reversal open. |
| [Does one forecast win across protocols?](Sweep.lean) | `sweep-order` | Keep the training grid fixed. A changed reserved row can reverse the ranking. The comparison establishes a finite inequality only. |

## Replay the receiving examples

```sh
python3 -IB tests/check_models.py --checkout --lean "$LEAN_BIN"
```

The test compares exact results from public examples with Lean propositions and changes selected answers to make sure the check refuses them. It separately applies two earlier theorems about [currents](../../analyze-nonequilibrium-systems/references/Currents.lean) and [attribution](../../study-evolutionary-dynamics/references/Attribution.lean) with their recorded propositional extensionality dependency. The new proofs report empty axiom sets. The examples exercise the host programs on specified inputs. They leave general program correctness and empirical questions open.
