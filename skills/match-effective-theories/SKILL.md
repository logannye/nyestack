---
name: match-effective-theories
description: Establish agreement between a microscopic theory and an effective description in their overlap regime. Use for matching coefficients, integrating out heavy modes, scheme conversion, power counting and truncation uncertainty.
---

# Check a matching calculation in the shared regime

Specify the two descriptions, the observable both compute and the accuracy being claimed. Separate fitting a coefficient, testing an independent prediction and controlling the remainder over a range.

1. **Find the overlap.** Give the relevant scales and dimensionless expansion parameters. Identify light fields, symmetries, thresholds and nonanalytic contributions that both descriptions must retain. Check that both calculations apply at the chosen external momenta. Near a new threshold or a strong enhancement, revisit the degrees of freedom and counting.
2. **Fix conventions.** Align states, field normalization, units, operator basis, regulator, subtraction scheme, matching scale and perturbative order. Track redundant operators, mixing and any field redefinitions. Compare physical observables after converting conventions. Use [symmetry checks](../audit-quantum-symmetries/SKILL.md) for quantum constraints. Hand repeated scale evolution to [renormalization flows](../control-renormalization-flows/SKILL.md).
3. **Solve the matching conditions.** Expand both calculations in the same small parameters. Separate shared infrared terms from the short-distance contribution. Verify cancellation of regulator artifacts at the working order. Project onto independent structures and check the rank of the coefficient system. Carry any [undetermined directions](../bound-inverse-problems/SKILL.md) into predictions.
4. **Test what the fit did not fix.** Reserve independent momenta, channels or observables before fitting. Evaluate them without retuning, including correlations from shared inputs. Compare successive orders and residual scale dependence. Label an estimate from the next term as such unless a [remainder bound](../certify-numerical-computation/SKILL.md) is proved. Recheck affected predictions after changing a scheme, threshold or fit.

For the [physics workflow](../engineering-mode/references/physics.md) send the operator dictionary, validity range, scale, parameter covariance or bounds, fitted conditions and independent predictions to the receiving worker. For a [scattering amplitude](../analyze-scattering-amplitudes/SKILL.md) also match the analytic sheet and channel normalization.

## A fit at one momentum

From this directory run the [example](scripts/example.py) with Python 3.10 or later.

```sh
python3 -IB scripts/example.py
```

Take x = Q²/M² in [0,1) and full amplitude 1/(1+x). The order-p geometric series has signed remainder R(x) = (−x)ᵖ⁺¹/(1+x). Adjust its constant term to fit at a. The independent discrepancy at b must then be at most |R(a)| + |R(b)|. Adding a spurious term b − a preserves the fit but exceeds this bound in the worked case. Unequal scheme labels stop the comparison pending conversion. These are exact checks for a specified rational model, with no general guarantee about an asymptotic expansion.
