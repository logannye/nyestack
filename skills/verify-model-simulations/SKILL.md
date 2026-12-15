---
name: verify-model-simulations
description: Prove that one model of computation can simulate another with the required uniformity, progress, output and resource overhead. Use for machine, circuit and oracle translations. Include quantum state preparation and readout when translating query bounds.
---

# Transfer an algorithm between models of computation

State the source machine family, the target family and the direction of simulation. Give the legal inputs and success criterion. A simulation of every source machine transfers an upper bound to the target. Transferring a lower bound in the opposite direction needs an obstruction for all relevant target machines and the cost substitution.

1. **Encode the run.** Identify the size parameter on both sides. Relate initial configurations, including input access, advice, random tapes, oracle gates and blank space. For a uniform circuit family give the constructor and its own resources. A separate circuit for each size can contain information the constructor cannot obtain.
2. **Match a step.** From any related reachable states and legal source step show how a finite target segment restores the relation. Specify the invariant during that segment and a bound or decreasing measure for internal steps. Account for all permitted target choices when proving soundness. For a distributional simulation give the coupling or accumulated error on the observable event.
3. **Decode.** Match halting, acceptance, rejection and required witnesses. Try a collision between source configurations that need different answers. If the result uses a compact representation, give the cost of expanding it when the caller needs explicit output.
4. **Sum the overhead.** Charge generation, setup, transition work, precision, peak live bits and decoding. For parallel resources charge fan-in, size and dependent rounds separately. Substitute the input length and range of reachable states before simplifying. Use the [quantum checklist](references/quantum-computation.md) for coherent access, amplification and readout.

Return a simulation lemma with its resource transformation, first failing step or unresolved assumption. When dividing the proof, pin the encoding and state relation for every worker and replay one boundary trace through the entire decoder. See the [computer science guide](../engineering-mode/references/computer-science.md). Use [complexity bounds](../prove-complexity-bounds/SKILL.md) for a single model and [model checking](../verify-computational-models/SKILL.md) for reachability under specified transitions.

## Squaring on a bit machine

Start at 2. After i squarings the exact integer is 2 raised to 2ⁱ, so writing it in binary takes 2ⁱ + 1 bits. A single register holding that integer at unit cost hides even the cost of the final output.

Suppose instead the required answer is the residue modulo an n-bit integer m ≥ 2 after n squarings. Maintain the unique residue in [0,m) after initialization and after each step. Squaring preserves congruence. Each product fits in 2n bits. Schoolbook multiplication and long division take O(n²) bit operations per step, giving O(n³) work with O(n) working bits. Decoding the exact integer from that residue would break the contract.

Run the [example](scripts/example.py) from this directory with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

For m = 251 the eight-step run uses at most 16 product bits. The exact answer requires 257 bits. The script checks the residue and widths at every step against a separate modular exponentiation.
