---
name: prove-decidability-reductions
description: Prove decidability or undecidability using effective encodings, total procedures or reductions. Separate termination, both directions of answer preservation, promises and resource bounds.
---

# Check which decision problem the algorithm settles

Write the input languages A and B with effective representations, validity rules and promises. Specify whether the claim concerns all encodings or a promised subclass. State the output required on malformed inputs. Pin auxiliary information and the permitted computation model.

1. **Orient the reduction.** For a many-one reduction A ≤ B, give a total computable f with x in A exactly when f(x) is in B. A decider for B would decide A. Known undecidability of A would therefore rule out a decider for B. Neither implication works by simply exchanging A and B.
2. **Build the input.** Show f is effective, produces a finite valid target instance and respects promises. Include fresh symbols, encodings of unbounded objects and edge cases. If using an oracle algorithm instead, specify legal queries, adaptive branching and termination with the promised oracle. Label the actual reduction type.
3. **Prove both directions.** Map a positive source instance to a positive target. From an arbitrary successful target computation recover a valid source answer. Test spurious witnesses introduced by padding, zero steps, empty structures or invalid codes. A one-way implication may leave false positives.
4. **Discharge termination.** Prove the decider halts on both answers. A dovetailed search needs an exhaustive disjunction of terminating cases. Check a negative instance on which naive witness enumeration would diverge. For a time or space claim, also use [prove-complexity-bounds](../prove-complexity-bounds/SKILL.md).

Record the encoding version, reduction direction, totality proof, two implications and oracle assumptions. If workers divide the implications, require the same transformation and domain for both. Use [analyze-definability](../analyze-definability/SKILL.md) when a translation must fit a logical fragment. See the [mathematics guide](../engineering-mode/references/mathematics.md).

For an arithmetic stopping rule, check [effective exceptional sets](../prove-arithmetic-reductions/references/effective-arithmetic.md). For a universality claim specify the [simulation](../verify-model-simulations/SKILL.md) from initialization through decoding. When several reductions carry time or gap claims, check the [composed bounds](../prove-complexity-bounds/references/reduction-chains.md).

## Does an automaton accept any nonempty word?

Reduce this question for a finite deterministic automaton to reachability of an accepting state. Create a fresh source with edges to every one-symbol successor of the original start. Keep every transition edge. A nonempty accepted word supplies a path from the fresh source. Conversely, each edge of such a path has a witnessing symbol, including the first. Searching with a visited set halts even if no accepting state is reachable.

Run [the example](scripts/example.py) here with `python3 -IB scripts/example.py`. It compares both reductions with direct word enumeration on all 64 two-state binary automata with fixed start. A shortest positive word has length at most two in this domain, since a repeated state among the positive-length prefixes permits deletion of a loop. Ordinary reachability from the original start wrongly accepts a machine whose only accepted word is empty.
