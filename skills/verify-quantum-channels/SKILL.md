---
name: verify-quantum-channels
description: Check complete positivity with an entangled reference, trace conditions, Kraus and Choi conventions, and the scope of a quantum communication claim.
---

# Does the operation work on part of an entangled state?

Write the proposed linear map Φ from input operators to output operators. Pin both dimensions, bases, tensor order, the accessible systems, the reference, side channels and any preshared resources. If only a restricted preparation set is physical, identify the [subsystems](../identify-quantum-subsystems/SKILL.md) and the domain before testing for an extension. Normalizing a successful branch by its input-dependent probability generally makes it nonlinear.

1. **Recover the operation.** Use matrix units Eᵢⱼ. In input-first order build J = Σ Eᵢⱼ ⊗ Φ(Eᵢⱼ). Recover Φ(ρ) by tracing the input of (ρᵀ ⊗ I)J. If supplied Kraus operators Kₐ, compare Σ Kₐ Eᵢⱼ Kₐ† with every block, including off-diagonals. For the normalized maximally entangled state the output is J divided by the input dimension.
2. **Check the two obligations separately.** In finite dimensions complete positivity is equivalent to J being positive semidefinite. A negative quadratic form is a reference-assisted witness. Check Tr_out J = I for a channel, or ≤ I for a completely positive branch, and require all outcomes of an instrument to sum to a channel. Preserve uncertainty near zero with an [exact matrix certificate](../certify-optimization/SKILL.md). Replacing negative eigenvalues changes the map.
3. **Bound the claim.** For an approximate implementation, state the distance and its quantifier over references. A small error on basis states alone misses loss of coherence. For [coding](../apply-information-theory/SKILL.md), fix the communication task, assistance, dependence across uses and error criterion. A finite code supplies a point at that block length. An achievable asymptotic rate needs a sequence with controlled error. A converse must bound every allowed code, including entangled encodings. Justify any reduction to a single use.

For an unassisted memoryless quantum channel, challenge a proposed single-use coherent information ceiling with a correlated input on n uses. Purify it with reference R, compute [S(Bⁿ) − S(RBⁿ)]/n on the output, and bound entropy errors. Exceeding a certified one-use supremum disproves the proposed additivity. Exceeding a trial input value alone leaves the supremum open.

Give the [physics workflow](../engineering-mode/references/physics.md) the map, conventions, support, witness and error metric. Pass the time-indexed family and preparation to [open dynamics](../analyze-open-quantum-dynamics/SKILL.md) or the joint error model to [error correction](../verify-quantum-error-correction/SKILL.md). Recheck after reordering registers, discarding a flag or changing assistance.

## Test transposition on half a Bell pair

Run `python3 -IB scripts/example.py` here with Python 3.10 or later. The [example](scripts/example.py) checks real symmetric rational 4×4 Choi matrices for complex qubits by all principal minors. Transposition preserves eigenvalues of individual density matrices. Its Choi matrix swaps the two registers, so the minor on indices 1 and 2 is −1. The antisymmetric unit vector has expectation −1/2 in the normalized output. Conjugation by X passes both checks. Projection onto |0⟩ is completely positive and loses trace on |1⟩. The branch test also checks positivity of I − Tr_out J, including its off-diagonal terms. The script checks finite matrices and leaves coding rates open.
