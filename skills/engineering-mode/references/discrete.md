# Discrete contracts

Each [entry](proof-discrete.json) identifies a question, required inputs, a law, a receiving use, a challenge and an observation. Use `show --sources` to see the exact statement and its application in this installation. In a checkout the receiving examples live under `examples/verification/discrete`. Follow the [replay instructions](foundations.md) with the chosen entries and trusted pins.

## Start with the decision

| Decision | Select | What changes the answer |
|---|---|---|
| Admit concurrent work and traverse a snapshot | `reservations`, `keyset` | Two successes for one remaining unit or a missing cursor tie-breaker |
| Publish a payload and reduce a failing trace | `publication`, `trace-reduction` | A missing synchronization edge, a lost prerequisite or a different issue |
| Resume a migration and find its consumers | `restart`, `forbidden-path` | Repeated notifications or an incomplete import graph |
| Check source and credit a mutant | `lint-location`, `mutation-credit` | An unparsed source, build failure or failure at another assertion |
| Interpret a settlement event | `reversal` | An unknown event or an impossible prior phase |
| Release a buffer and schedule its writes | `live-bytes`, `borrow-return`, `vector-tail` | A live callback, unbilled bytes or an address beyond the tail |
| Select results across workers | `shard-order` | A second tie-breaker, changed snapshot or record without one owner |
| Check an algebraic certificate | `multiplier`, `three-products` | An unproved identity, a changed notion of equality or an overwritten sum |
| Transport a logical conclusion | `definability`, `positive-word` | A moved parameter or a zero-length path |
| Bound the cost of a machine | `shortest-reset`, `materialization` | A different word for each pair or omitted output cost |
| Check a game policy or deviation | `observation-policy`, `unilateral` | A hidden observation or a missing alternative |

```sh
python3 -IB skills/engineering-mode/scripts/proof_library.py find --guide verify-memory-safety --have initialized-prefix
python3 -IB skills/engineering-mode/scripts/proof_library.py show borrow-return live-bytes --sources
```

## Follow one use

For a canceled callback, fix a buffer of capacity eight with six initialized bytes. A borrower reads four bytes starting at offset two. The admission checker for this example also requires a two-byte alignment. [The lifetime law](Lifetime.lean) proves the accepted read has a live ticket and fits the initialized region. The receiving example in `AllocationUse.lean` shows that releasing the buffer requires a return even after cancellation. The separate [byte cap](Budget.lean) applies only to reservations that include every live allocation.

`tests/check_discrete.py` checks the concrete accepted trace, an early free and a read past the initialized end through the installed checker. It submits 94 observed results to Lean, including atomic publication decisions, exact source locations and reachability through re-exports. A deliberately reversed read verdict must be rejected. These tests connect the examples to the implementation at the specified inputs. The Lean laws quantify over the stated model. Connecting a new binary, parser, graph extractor or allocator requires a separate refinement argument.

For the algebraic case, [the recursion](Convolution.lean) is defined on coefficient functions with a supplied equality. Zero-extend finite arrays. The theorem quantifies over every coefficient and recursion depth. The client in `ArithmeticUse.lean` computes the middle coefficient of the square of `1 + x + x²`. Both shifted terms contribute, and the low product still contributes one. The answer is three. No runtime improvement follows from this identity.
