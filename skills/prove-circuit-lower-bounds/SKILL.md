---
name: prove-circuit-lower-bounds
description: Prove a lower bound for an explicit function against a specified circuit or formula class. Check every allowed gate, restriction, depth and size before extending the result to a stronger model.
---

# Separate the target from every allowed circuit

Fix the Boolean function family and explain how to evaluate it or construct its truth table within the claimed resource bound. A count of hard functions leaves the explicit family unidentified. State the input lengths covered, gate basis, fan-in, depth, size measure, sharing, uniformity, advice and error criterion. Give the precise quantifiers for a lower bound at one length, infinitely many lengths or all sufficiently large lengths.

1. **Bound every competitor.** Choose a measure small on inputs and constants. Derive its behavior at each allowed gate. Propagate the estimate in topological order with each resource tracked separately. A sum over subtrees can double-count shared gates when used as a circuit size bound. For a counting argument include every legal wiring and all free parameters.
2. **Separate a named target.** Establish an incompatible estimate under the same definitions. If using restrictions, prove that for each candidate a common restriction both simplifies that circuit and leaves a hard residual target. Two positive probabilities alone do not guarantee intersection. Account for all gates and rounds and preserve the approximation guarantee if needed.
3. **Strengthen the competitor.** Change one gate or allow reuse. Identify the first estimate this breaks and try to construct a small circuit in the new model. To transfer an impossibility to a stronger class, show its hypothetical efficient computation would give a forbidden one in the weaker class with the required costs. A proof-system lower bound needs a separate link to the specified proof representation and proof length.

## Parity and the support of a gate

A variable is essential if flipping it changes the output on some input. A gate only depends on the union of its children's essential variables. At depth zero a wire depends on at most one variable. With fan-in at most two, induction bounds the support at depth d by 2ᵈ regardless of size or sharing. Parity depends on all n inputs because every flip changes its value. Thus depth is at least ⌈log₂ n⌉ for n ≥ 1. Balanced pairwise XOR achieves this bound when binary XOR is available.

Run `python3 -IB scripts/example.py` here. The [example](scripts/example.py) propagates possible supports through three levels on five inputs and checks the balanced construction on all 32 assignments. No depth-two output reaches all five inputs. Adding an unbounded parity gate allows depth one. The union argument survives, while the factor of two in the induction fails. This obstruction concerns depth. A claim about size needs its own argument.

Return the model, explicit family, universal estimate, separation, matching construction if known, and any missing transfer. Use the [computer science guide](../engineering-mode/references/computer-science.md) for barriers and [formalization](../formalize-mathematics/SKILL.md) for replay.
