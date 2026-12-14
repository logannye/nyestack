---
name: certify-numerical-computation
description: Establish a rigorous enclosure for a real quantity over its full input domain. Check nonlinear evaluations, roots, quadrature, truncation and decisions near a threshold.
---

# Bound the quantity the conclusion uses

Fix the mathematical quantity, units, domain, singularities and required inequality. If the question concerns a machine implementation, also use [verify-numerics](../verify-numerics/SKILL.md) to account for actual formats, reductions and branch decisions.

1. **Separate the errors.** Write a chain from the original quantity through its finite approximation to the reported interval. Bound input uncertainty, omitted terms, discretization and arithmetic independently, then propagate them through the same operations. An exact sum of finitely many terms still needs a tail bound. Use [uniform estimates](../prove-uniform-bounds/SKILL.md) when a constant must hold across resolutions.
2. **Choose a certificate.** Use rational identities or outward-rounded intervals with verified elementary functions. Justify each division, coordinate change and branch over the whole domain. A sign change of a continuous function establishes a zero, a derivative of one strict sign gives uniqueness there, and a claim of completeness requires exhausting the rest of the domain. For quadrature, bound the integral of the remainder, including singular endpoints.
3. **Narrow the cause of uncertainty.** If repeated use of a variable widens an interval, try a factored expression, a local expansion with bounded remainder or a covering subdivision. Prove that no cells were skipped. Additional precision helps rounding errors but cannot remove genuine input ambiguity.
4. **Make the decision.** Compare the enclosure with the acceptance region using the correct endpoint convention. If inconclusive, return the unresolved cell and a refinement. To refute a universal claim, retain an admissible point or a rigorous obstruction. Record the input, enclosure, software and remaining hypotheses. Recheck when precision, transformations or model assumptions change.

## Try a continuous range

From this skill directory with a matching sibling installation of `engineering-mode`, run

```sh
python3 -IB ../engineering-mode/scripts/science.py certify-numerical-computation examples/problem.json examples/evidence.json
```

The [problem](examples/problem.json) asks whether x(1−x) is in [0, 1/4] on [0, 1]. The [split](examples/evidence.json) at 1/2 lets the [checker](scripts/check.py) certify the exact range. In a copy, remove the split. A single cell gives only [0, 1/2], so the verdict is unresolved. Lowering the requested ceiling to 1/5 instead gives a refutation at 1/2.

The [method](references/method.md) supports rational functions of one real variable. A quotient with a canceled factor can still be undefined at a required point. Have [symbolic computation](../perform-symbolic-computation/SKILL.md) check the identity and preserve the original domain.
