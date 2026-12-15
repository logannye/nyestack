---
name: test-measurement-consistency
description: Test whether physical measurements or predictions disagree after matching estimands and propagating correlations from common events, calibrators, theory inputs and nuisance parameters.
---

# Test a discrepancy on a common scale

Define the quantity each group actually estimates. Record reference frame, units, fiducial region, epoch, resolution and theory version. Recompute one result on the other's definition or stop at the mismatch. A parameter inferred under one cosmology may predict a different observable under another.

1. **Reconstruct dependence.** Trace raw events, control samples, corrections, reused fits and common theory inputs. Record each nuisance once with its signed sensitivities. Linear propagation gives JΣJᵀ for the shared part. Add the remaining covariance including any residual overlaps. Preserve uncertainty in estimated correlations. A systematic with no probability model may require a range of results.
2. **Freeze the comparison.** Specify the null, contrasts, statistic, tails and search family before ranking differences. For a pair with common mean use d = a − b and V = Vₐ + Vᵦ − 2C. Check positive semidefiniteness of the joint covariance. With V = 0 a nonzero d lies outside the assumed null support. Inspect rounding, model discrepancy and shared constraints before any significance claim.
3. **Calibrate the test.** For centered Gaussian contrasts with fixed covariance, check residuals in its null space before whitening on its range. The squared norm there has a chi-square law with degrees of freedom equal to the rank of the contrast covariance. For fitted, selected, asymmetric or nonlinear results instead justify a reference law or replay the entire joint fit on null simulations. Include cuts and shared nuisance draws. Apply [statistical error controls](../control-statistical-error/SKILL.md) across scans.
4. **Try to undo the tension.** Repeat with independently plausible calibration shifts, correlation ranges and theory variants. Compare a shared nuisance against an independent control measurement. Record how far the discrepancy moves and what information could narrow the range.

For the [physics workflow](../engineering-mode/references/physics.md), hand over aligned inputs, overlap ledger, covariance or joint draws, statistic, calibration and sensitivity results. Reopen when a dataset or common correction changes. Use [research evidence analysis](../analyze-research-evidence/SKILL.md) for the wider scientific interpretation.

## Two measurements, one common error

From this directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

The estimates differ by 1 and each variance is 1. With covariance 9/10 the common contribution cancels and the difference variance is 1/5. With independent errors it is 2. The script checks the covariance and squared standardized discrepancy. It supplies no null distribution for a particular experiment.
