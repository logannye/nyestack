---
name: verify-cryptographic-reductions
description: Check theoretical existence claims for cryptographic primitives and conditional reductions between security games. Track challenge distributions, adversary quantifiers, running time and success loss. Scope this to abstract mathematics.
---

# Check the implication between two security games

Name the assumption and requested primitive separately. Specify a security parameter, valid inputs, distribution of public and hidden values, challenge, permitted observations and winning event. Fix uniform or nonuniform algorithms, advice length, randomness and time bound. Write the order of the quantifiers before proposing the reduction.

For example, fix an efficiently evaluable family fₙ on n-bit strings. For every allowed probabilistic polynomial-time algorithm A, require that the probability of returning **any valid preimage** of fₙ(X), given 1ⁿ and fₙ(X) for uniform X, is negligible in n. Include A's coins. For each positive c, this probability must eventually be below n^(−c). The threshold may depend on A and c. Use the [one-way function definition](https://www.cs.cornell.edu/courses/cs6830/2009fa/scribes/lecture3-owf.pdf#page=2) with an explicit choice of adversary class.

1. **Construct the implication.** Given any successful adversary for the proposed construction, build an allowed algorithm for the assumed hard game. List every observation it must simulate and what the assumption actually supplies. Prove equality of the joint laws or bound the difference. Matching marginals can hide incorrect correlations.
2. **Calculate the loss.** Condition on each branch, including aborts and failure. Bound success in the assumed game from below in terms of success in the new game. Account for the number of calls, sampling, representation lengths, simulation cost and error. Check that a non-negligible gain still contradicts the premise. Conditioning on an exponentially rare event can destroy that conclusion.
3. **Limit the claim.** A hard worst-case instance gives no frequency bound under the challenge distribution. For a public-key encryption claim require an explicit key distribution, correctness argument and the chosen secrecy game. Record each extra assumption, including any special ability of the secret-key holder. Proving one-wayness alone leaves those obligations open.

## Condition a finite game

Run `python3 -IB scripts/example.py` here. The [example](scripts/example.py) samples a uniform index in a table with entries 0,0,0,0,1,2,2,3. Condition on an even output. An answer rule returning index 1 always wins on output 0 and loses on 2. Its conditional success is 4/6. Sampling distinct even labels uniformly would instead give 1/2.

In the original game the reduction calls that rule once on an even challenge and aborts otherwise. Its success is (6/8)(4/6) = 1/2. A second rule fails only on label 3 and still wins 7/8 of the time. These are finite probability calculations. They establish no asymptotic hardness or security.

Return the quantified games, simulation, time and probability inequalities, assumptions and first unresolved implication. Consult the [computer science guide](../engineering-mode/references/computer-science.md) for related reductions and [statement review](../verify-theorem-correspondence/SKILL.md) before formal replay.
