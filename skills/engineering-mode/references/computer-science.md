# Investigate a theoretical computer science claim

Write down the next implication that could fail. “P versus NP” names a subject. “Would this argument survive access to an arbitrary oracle?” identifies a test. For a problem taken from a list, [check its current status](../../resolve-problem-status/SKILL.md) against a dated formulation, including promises, revisions and partial results. Preserve priority and attribution with [prior art](../../map-prior-art/SKILL.md).

## Pick the guide by the missing argument

| Question | Guide | What could change the answer? |
|---|---|---|
| Can we simulate this machine within the budget? | [verify-model-simulations](../../verify-model-simulations/SKILL.md) | Uniform generation, growing words, precision or output costs. |
| Why does the total cost stay small? | [derive-amortized-bounds](../../derive-amortized-bounds/SKILL.md) | One charge spent twice, an initial potential or a stronger comparator. |
| What recursive algorithm follows from this identity? | [verify-algebraic-algorithms](../../verify-algebraic-algorithms/SKILL.md) | Singular specialization, padding or growing coefficients. |
| Does a word work for the whole automaton? | [analyze-automata-and-words](../../analyze-automata-and-words/SKILL.md) | Exchanging the choice of word with the choice of states. |
| Can we find the structural witness? | [derive-graph-decompositions](../../derive-graph-decompositions/SKILL.md) | A decomposition given to a solver may be absent from a recognition input. |
| Can a deterministic program construct the promised set? | [construct-derandomizations](../../construct-derandomizations/SKILL.md) | Enumerating seeds or using advice may exceed the allowed model. |
| Does a known obstruction cover the proposed method? | [audit-proof-barriers](../../audit-proof-barriers/SKILL.md) | An assumption, oracle convention or quantifier can limit the obstruction. |
| Is the hard family beyond every allowed circuit? | [prove-circuit-lower-bounds](../../prove-circuit-lower-bounds/SKILL.md) | A new gate or a stronger class may invalidate the measure. |
| How many bits must separate input holders exchange? | [prove-communication-bounds](../../prove-communication-bounds/SKILL.md) | A monochromatic set may fail to be a transcript rectangle. |
| Does the security implication preserve the experiment? | [verify-cryptographic-reductions](../../verify-cryptographic-reductions/SKILL.md) | A different ensemble, adversary or success criterion changes the theorem. |

Use [computational complexity](../../prove-complexity-bounds/SKILL.md) for a resource bound in one model, including ordinary decision trees. For a yes/no reduction without a cost claim, use [decidability](../../prove-decidability-reductions/SKILL.md). A canonical labeling needs [symmetry](../../justify-symmetry-reductions/SKILL.md). Expected cost over a distribution needs [probability](../../prove-probabilistic-bounds/SKILL.md). For code choices and measurements, use [algorithm design](../../design-algorithms/SKILL.md) and [performance](../../measure-performance/SKILL.md).

### Six questions within those and adjacent guides

| Check | Read alongside the owning guide | Confirmed fact |
|---|---|---|
| Do transformed instance sizes and call counts preserve a saving or gap? | [Reduction chains](../../prove-complexity-bounds/references/reduction-chains.md) | `reduction-chain` |
| What forces a larger counterexample into the checked domain? | [From finite cases to all sizes](../../analyze-minimal-counterexamples/references/cutoffs.md) | `finite-cutoff` |
| Does one construction meet both geometric and resource bounds? | [Construction cost](../../certify-geometric-realizations/references/construction-cost.md) | `geometric-construction` |
| Can the algorithm find every exceptional case within the stated bit bound? | [Effective arithmetic](../../prove-arithmetic-reductions/references/effective-arithmetic.md) | `effective-arithmetic` |
| Are the permitted contexts and the quantifiers on reduction paths correct? | [Normalization and rewriting](../../develop-mathematical-theory/references/normalization.md) | `normalization` |
| Does a quantum query saving survive preparation, errors and readout? | [Quantum computation](../../verify-model-simulations/references/quantum-computation.md) | `quantum-computation` |

From an installed skills directory with Python 3.10 or later, start with the natural question. Read the proposed guide and its exclusions. A fact is an explicit confirmation of the decision. A file observation alone cannot impose it.

```sh
router=engineering-mode/scripts/route.py
python3 -IB "$router" plan --query "Does a proof of P ≠ NP relativize?"
python3 -IB "$router" open audit-proof-barriers
python3 -IB "$router" plan --fact quantum-computation
python3 -IB "$router" plan --fact query-lifting
```

The last two requests pair a simulation or communication argument with a resource bound. For a direct protocol argument alone use `--fact communication-bound`. The planner never launches a proof tool. Each new specialist has a small Python example. Check its input domain before adapting it. A passing demonstration establishes only the facts checked there.

## Work a proof plan alone or across workers

Fix a total deterministic transition on a nonempty finite state set. A word acts left to right. A reset word takes **all** states to one state. The [example plan](../../analyze-automata-and-words/examples/reset.json) asks for a word of length at most (n−1)² whenever some reset word exists. Two possible arguments share that goal.

1. If every pair merges within d letters, choose a distinguished state. Merge the remaining images into its current image one at a time. Determinism preserves previous merges. This costs at most (n−1)d letters. Taking d = n−1 would suffice. The three-state example has a four-letter reset word but a pair that needs three letters, so this proposed premise fails.
2. Give every prefix a natural-valued potential initially at most (n−1)². From each non-reset prefix exhibit a nonempty continuation whose length is paid for by the decrease. The conditional proof terminates. **Constructing that potential remains open in this plan.**

```sh
planner=plan-proof-reductions/scripts/plan.py
sample=analyze-automata-and-words/examples
python3 -IB "$planner" "$sample/reset.json" --lanes 3
python3 -IB "$planner" "$sample/reset.json" --lanes 3 --records "$sample/reviewed.json"
```

The first run partitions four jobs. The second preserves the failed pair premise and two conditional results. Only `find-potential` is ready. The [reviewed returns](../../analyze-automata-and-words/examples/reviewed.json) use the digest of [ResetRoutes.lean](../../analyze-automata-and-words/references/ResetRoutes.lean) as the demonstration context. Changing that context invalidates the tickets. Use [the planner's return procedure](../../plan-proof-reductions/references/plan.md) to bind real work to the complete environment and reconcile grants. A ticket identifies inputs. It cannot establish truth.

As a separate check, [Sumset.lean](../../derive-amortized-bounds/references/Sumset.lean) follows one translation of [Mundhra, Algorithm 2.1 and Theorem 2.11, v1](https://arxiv.org/pdf/2504.16393v1#page=10). The sorted result passes. Successful advances alone sum to 33, above the proposed 32. This challenges the concrete count in that translation. It leaves the asymptotic question open.

## Review the exact result

Record the statement, input encoding, model, quantifier order, promised outputs, costs, sources, proof dependencies, witness and failed controls. Carry a single model and the same output witness across workers. A lower bound in a restricted model needs a separate transfer to a larger class. A finite search needs a [coverage check](../../verify-exhaustive-search/SKILL.md) and a [bridge to the claim](../../lift-computational-certificates/SKILL.md).

For the two Lean examples, use Lean 4.29.1 with warnings as errors. Review [statement correspondence](../../verify-theorem-correspondence/SKILL.md) and [axioms](../../audit-proof-dependencies/SKILL.md) independently. In the source checkout run `python3 -IB tests/check_tcs_proofs.py --lean "$LEAN_BIN"` with an absolute path to that compiler. It replays the named declarations against restated contracts and tests three invalid substitutions. It does not prove that the Lean translation matches the paper line by line. Follow the [mathematical review](mathematics.md) for formal replay, joint assumptions and independent challenge before claiming a result.

For the connection to physical states, instruments and dynamics, use the [physics guide](physics.md). Keep formal equivalence, computational cost and experimental agreement as separate conclusions.
