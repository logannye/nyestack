---
name: analyze-open-quantum-dynamics
description: Test a reduced quantum evolution, Lindblad generator, Markov approximation or environmental memory claim against preparation, coherence revivals and interventions across times.
---

# Can one noise model explain the whole experiment?

Specify the [system and environment](../identify-quantum-subsystems/SKILL.md), joint preparation, correlations, clock, control pulses and measured observables. Changing a system preparation can change the bath. In that case identify the operational domain before postulating a channel on arbitrary initial states.

1. **Check each time.** Verify the [quantum channels](../verify-quantum-channels/SKILL.md) Λₜ and Λ₀ = identity on the declared domain. For a finite-dimensional time-independent Markov model, write the Hamiltonian commutator and dissipator in a fixed traceless orthonormal operator basis. Check the Hamiltonian is Hermitian and the dissipative coefficient matrix is positive semidefinite after separating Hamiltonian terms. Compare the exponential of the generator with all observations. A matrix logarithm can have several branches.
2. **Challenge composition.** For a homogeneous semigroup require Λₜ₊ₛ = ΛₜΛₛ. For divisibility by completely positive, trace-preserving maps seek a channel V with Λₜ = VΛₛ for t ≥ s. When Λₛ is singular, test kernel inclusion first and solve for a channel extension on the whole space. Inverting a small singular value can amplify measurement noise. Propagate joint errors and test an allowed alternative.
3. **Probe memory.** State the bath correlation time, relaxation time and frequency separations used for weak coupling, coarse graining and secular approximations. Bound the neglected terms over the claimed duration. Compare at least two preparation or intervention histories ending with the same system state. A process tensor model must also obey positivity and causal trace constraints. Allow for pulse imperfections before assigning a discrepancy to the bath.

Return the interval, fits, excluded generators, remaining memory alternatives and a discriminating intervention in the [physics workflow](../engineering-mode/references/physics.md). Give the complete correlated law to a [decoder study](../verify-quantum-error-correction/SKILL.md). Reopen on changed reset, cadence or initial correlations.

## Two dephasing kicks

Run `python3 -IB scripts/example.py` here with Python 3.10 or later. The [example](scripts/example.py) assigns joint probabilities to bits A,B controlling successive Z operations. Coherences c₁,c₂ are the averages of (−1)ᴬ and (−1)ᴬ⁺ᴮ. Both channels are physical. A finite constant dephasing rate without rotation requires 0 < c₁ ≤ 1 and c₂ = c₁² at equal steps. Divisibility here requires |c₂| ≤ |c₁| by distinguishability of the two X eigenstates. If c₁ is nonzero, dephasing by c₂/c₁ suffices. Two zeroes admit the identity as intermediate map.

Repeating the same random bit gives a revival from 1/2 to 1. Two other laws both give 1/2 then 1/4 and fit the sampled semigroup. Reset the qubit to the positive X eigenstate after the first kick while preserving the classical noise record. Final X expectations differ, 1/2 versus 3/4. Even exact agreement at both times leaves this intervention undecided.
