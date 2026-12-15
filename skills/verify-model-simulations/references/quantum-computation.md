# What does a quantum query buy?

State a promise problem or output relation and a uniform circuit generator. Record its classical cost, allowed gates, ancillas and how measurements control later gates. List the input format, state preparation, oracle action on basis states and any access to its controlled or inverse form. Keep a theorem relative to the named oracle until its implementation and cost are established. Use [complexity bounds](../../prove-complexity-bounds/SKILL.md) for the comparator under the same access rules.

1. Prove the output law before rounding. Check interference by tracking complex amplitudes through the circuit. A global phase is invisible. A relative phase can affect the answer. Include the cost and probability of heralding a successful preparation.
2. Reserve a precision margin. For unitary gates with operator norm errors δᵢ, telescope the products on a unit vector to bound state error by Σδᵢ. Expanding the difference of the two measurement probabilities for an effect of norm at most one gives the safe bound 2Σδᵢ. Charge the actual gate synthesis needed for that tolerance. Noisy channels require a compatible channel estimate.
3. For independent fresh runs on the same fixed input, bound majority failure from the per-run error including precision. Reusing correlated outcomes can erase the improvement. Include reinitialization, uncomputation, output bits, measurement, decoding and aggregation. Mark unknown costs explicitly and retain the query count.
4. For a quantum lower bound, require an argument covering superposed queries and arbitrary allowed intervening gates. A classical transcript obstruction can fail on coherent inputs. Preserve any open adversary or polynomial-method lemma separately.

## Two input bits

Prepare the equal superposition of indices 0 and 1. One phase query multiplies amplitude i by (−1) raised to the input bit at i. A Hadamard produces the normalized sum and difference. Equal bits give outcome 0 and unequal bits give 1. With exact access the result is deterministic.

From the skill directory run the [example](../scripts/quantum_computation.py).

```sh
python3 -IB scripts/quantum_computation.py
```

The first check computes both output probabilities on all four inputs. A separate noisy example assumes independent errors of 1/4. Three runs reduce the error to 5/32 and require three queries. Without an oracle implementation the total work stays unknown. A second cost sheet assigns 20 units per oracle call, two gates, one readout and two units for majority, giving 71 units in this illustrative model.
