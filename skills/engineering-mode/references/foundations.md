# Reuse a mathematical rule

Start with a question the receiving project can state and check. Each entry gives a law, an application that depends on that law, and a challenge to a nearby inference. The [table](proof-foundations.json) records the assumptions, observation and limits. The [reader](../scripts/proof_library.py) returns precise paths into the same formal targets checked by the repository.

For a receiving question without a known method name, [search by structure](science-foundations.md). Compare ordered hypotheses and known failures in the [additional core methods](proof-science.json). The [optional clients](advanced-clients.json) use their own dependency and axiom limits.

## Choose a foundation

| Question | Existing connection | What the new law establishes | Boundary |
|---|---|---|---|
| [Category theory and universal constructions](Universal.lean) · `products` | A1 reductions and partial searches | Two implementations satisfying the universal product laws are isomorphic under the chosen arrow equality. A tagged request routes a reduction to the correct client. | Matching both outputs leaves a hidden bit unconstrained unless the mediator is unique. |
| [Theory morphisms and formal interpretations](Interpretation.lean) · `interpretations` | Typed application and ranked term transport | Translate sentences and substitutions forward, read models backward and compose supplied proof translators. Coverage of source environments gives reflection of validity. | Restricting models can introduce new validities. A second verifier needs a checked translator. |
| [Orders, lattices and fixed points](FixedPoints.lean) · `fixed-points` | [Dependency removal](Erasure.lean) | Arbitrary predicate meets and joins yield least and greatest solutions for a monotone operator. The removal checker computes the least solution for a certified graph. | A closed cycle can lack any grounded derivation. |
| [Programming language semantics](Semantics.lean) · `semantics` | Specification and refinement | The evaluator and derivation rules agree. Program equivalence is exactly agreement in every one-hole context of this language. | Agreement on one input does not extend to all inputs. |
| [Compilation and extraction](Extraction.lean) · `compilation` | A1 methods and executable checks | Compilation preserves continuation and stack behavior. Words round-trip and execution from the empty stack corresponds to a source derivation. | The proof ends at the specified stack interpreter. Word 4, underflow and extra results are refused. |
| [Abstract interpretation](Abstraction.lean) · `abstract-interpretation` | Observation loss and reachability | A Galois connection gives an optimal local transfer and a sound least-solution approximation. An invariant excludes an entire block of dependency nodes. | A projection can admit spurious reachable states. |
| [Certified linear algebra](Residual.lean) · `linear-error` | Numerical enclosures | Positive stability gap and defect bounds control forward error. For rows (1,1) and (1,2), the two error factors 3 and 2 are sharp. The weighted receiver bounds the first mean. | Exact nonnegative ticks on one common scale. A singular operator can hide error at zero residual. |
| [Measure](Valuation.lean) and [constructive probability](Weighted.lean) · `measure`, `weighted` | Existing stochastic proof obligations | Measurable pushforward preserves a given countable sum law. Finite positive laws compose with an exact numerator and product denominator. | The abstract summation law is supplied. Common conditional denominators are mandatory for the finite construction. |
| [Differential geometry](Tangent.lean) · `tangent` | Coordinate and observable questions | Push derivations forward by pulling observables back. Prove the chain and inverse laws. Test the coordinate swap on first jets with two coefficients. | Smoothness and chart assumptions belong to the receiver. A fixed anisotropic metric can change under a swap. |
| [Program synthesis](Synthesis.lean) · `synthesis` | A1 searches and abstention | Construct an implementation with a universal proof or retain a counterexample for every candidate in the exhausted list. Pass the selected term through compilation. | The concrete procedure handles affine expressions over naturals. A wider grammar may succeed. |
| [Information sufficiency](Sufficiency.lean) · `sufficiency` | [Decoders and separating pairs](Observation.lean) | Identify the coarsest partition for a family of queries. Construct inverse maps on reachable readings using explicit representatives. | Preserving today's answer can lose tomorrow's answer. No guarantee off the image. |
| [Extensibility](Extension.lean) · `extension` | Reuse of methods and typed bridges | A model expansion reflects old entailments. The extended language expresses a square predicate outside the old single affine equations. A doubling predicate is already expressible. | Expressiveness, semantic conservativity and reverse translation of proof terms need distinct evidence. |

The additional `ordered-ports` entry uses [dependent composition](Telescope.lean). It checks that two specializations with the same witness agree with the A1 method. Separate proofs at inconsistent parameter choices cannot supply the combined answer.

## Inspect and replay

Use the trusted checkout or the installed `engineering-mode/scripts` directory. The examples below use a checkout. Replace `LIB` with the installed script path when working elsewhere.

```sh
LIB=skills/engineering-mode/scripts/proof_library.py
LEAN_BIN="$(ELAN_TOOLCHAIN=leanprover/lean4:v4.37.1 elan which lean)"
python3 -IB "$LIB" describe --lean "$LEAN_BIN"
python3 -IB "$LIB" find --query "forward error" --have common-scale
python3 -IB "$LIB" find --guide design-verified-core --direction construct
python3 -IB "$LIB" show --sources semantics compilation synthesis ordered-ports
```

`find` matches every word, ignores case and filters on exact guide and direction names. `--have` only changes the list of open premise names. The installed router still owns mandatory guide selection. `show` includes pins for every source and optionally returns the UTF-8 sources under their Lean filenames. It selects modules by full path. Replaying two different modules with the same short name together requires an explicit bridge.

Use a trusted local installation and an independently approved Lean distribution. Compare the reported provider and binary pair with the receiver's approved pins before supplying them. Set `PROVIDER` and `TOOL_PIN` from those approvals. A hash printed by an unreviewed checkout has no approval authority.

```sh
python3 -IB "$LIB" replay semantics compilation synthesis ordered-ports \
  --lean "$LEAN_BIN" --pin "$PROVIDER" --tool-pin "$TOOL_PIN" --trusted-local
```

NyeStack and the Engine both target the release in the [environment lock](lean-environment.json). Each replay uses its own import directory. It compiles the pinned transitive sources, runs the sibling `leanchecker`, checks each application for a dependency path to the advertised law and requires an empty printed axiom set for each named root. The dependency test establishes a syntactic link. A reviewer must still check the meaning of the target and the objection. The receipt identifies the actual verifier, provider, source digests and checked roots.

To answer a new question, import the selected source into the recipient environment, supply typed evidence for each premise and check the final application. Keep a changed theory, goal or assumption open until checked again. Use the [Engine reader](engine-read.md) for external answers and the [project evidence path](knowledge.md) for retained outputs. A library replay changes no Engine state, default, permission or project decision.

## Maintain the package

The repository copy of each example is authoritative. The [generator](../scripts/proof_pack.py) takes only registered public Lean examples. It makes the same bytes available to an installed client that lacks the repository checkout. Regenerate after changing an example, then regenerate the capability index and review the diff. The protected comparison checks all source hashes, including the A1 capability imported by the method telescope.

```sh
python3 -IB skills/engineering-mode/scripts/proof_pack.py --check
python3 -IB tests/check_foundations.py --checkout --lean "$LEAN_BIN"
```

The protected target list keeps one entry per line so each change is reviewable within the existing byte limit. Older assurance records retain their original schema and meaning.
