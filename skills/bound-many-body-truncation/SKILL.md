---
name: bound-many-body-truncation
description: Bound errors from a many-body basis cutoff, tensor network bond dimension or restricted variational space. Check omitted sectors, energy bounds and observable errors.
---

# Can the omitted states reverse the conclusion?

Specify the Hamiltonian, boundary, physical sector, volume, basis, retained projector P and discarded complement Q. State which quantity needs a bound and in which direction. Record state normalization, optimization residual, basis cutoff and bond dimension separately. If using fermionic states, check the [algebra and sectors](../audit-fermion-algebra/SKILL.md) before compression.

1. **Check the embedding.** Verify trial states belong to the intended form domain and sector. For nonorthogonal bases, control the Gram matrix and near-null directions. For a variational restriction of the same self-adjoint problem, the min-max principle gives upper bounds on ordered discrete energies below the essential spectrum when applicable. Subtracting two upper bounds gives no directed gap estimate. An effective Hamiltonian needs a comparison with the original one.
2. **Bound the missing block.** In a finite Hermitian problem let e be the minimum of PHP on P, QHQ ≥ dQ with d > e, and ‖PHQ‖ ≤ b. For a unit vector with retained and discarded lengths x,y, energy is at least e + (d−e)y² − 2bxy. Completing the square and using x ≤ 1 encloses the minimum in [e − b²/(d−e), e]. Verify d and b independently. If separation fails, expand the space or leave the lower bound open.
3. **Transport the observable.** A normalized single Schmidt truncation discarding squared weight ε has squared overlap 1−ε with its source. The pure-state trace distance √ε bounds the expectation error by 2‖O‖√ε for bounded O. For repeated truncations, propagate each error through later steps and include normalization and optimization. An unbounded observable needs tail control. Compare with a fully solvable small case.

Give [spectral analysis](../analyze-quantum-spectra/SKILL.md) the directed bounds, multiplicities, cutoff and observable. Record the remaining limits in the [physics workflow](../engineering-mode/references/physics.md). Require [uniform estimates](../prove-uniform-bounds/SKILL.md) before exchanging volume and cutoff limits.

## Missing the first excitation

Run `python3 -IB scripts/example.py` here with Python 3.10 or later. The [example](scripts/example.py) restricts energies 0, 1, 4, 7 to indices 0 and 2. It recovers the ground energy and overstates the gap as 4. Keeping indices 0 and 1 restores the gap 1. A separate block with e = 0, d = 4 and b = 1 gives [−1/4, 0]. For (4|00⟩ + 3|11⟩)/5 the X ⊗ X error after truncation is 24/25, larger than the discarded weight 9/25 and within the trace bound 6/5.
