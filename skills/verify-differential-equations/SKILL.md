---
name: verify-differential-equations
description: Verify proposed ODE or PDE solutions, existence, boundary and initial data, stability and discretization error. Turn a continuous residual into an observable error bound when justified.
---

# Check the solution against the full problem

1. **Specify the equation.** Record the domain, units, operator, coefficients, forcing, initial and boundary data, constraints and intended solution class. Include interface, gauge or compatibility conditions needed for uniqueness. Name the observable, time interval, norm and tolerated error.
2. **Check well-posedness.** Establish existence and the claimed uniqueness or selection principle. Distinguish classical derivatives, weak equations and entropy conditions. Check the hypotheses of the stability estimate on the actual coefficient range and domain. A small residual is ineffective near a singular operator without control of its inverse.
3. **Reconstruct the candidate.** Freeze the approximation and its interpolation between grid points. Compute the continuous or weak residual independently. Include boundary defects, jumps, transfer between meshes, solver tolerances and time stepping. Use [certified enclosures](../certify-numerical-computation/SKILL.md) for errors between samples.
4. **Budget the error.** Propagate residual and data errors through the stability estimate to the requested observable. Carry parameter, mesh and horizon dependence. Use [uniform bounds](../prove-uniform-bounds/SKILL.md) before passing to a limit and [dynamical systems](../analyze-dynamical-systems/SKILL.md) for long-time behavior.
5. **Try to falsify the result.** Use a manufactured solution, a wrong boundary condition and a mode invisible on the grid. Report the model, bound, worst witness and unverified assumptions. Use [scientific ML](../validate-scientific-ml/SKILL.md) to check how a surrogate and its training simulator relate to physical observations.

## A residual can vanish for the wrong solution

For −u″ = 0 on [0,1] with endpoints 0 and 1, both zero and x have zero equation residual. Only x satisfies the data. For a nonzero residual try the [Dirichlet problem](examples/problem.json) with the [subdivision](examples/evidence.json) from this directory, with a matching sibling installation of `engineering-mode`.

```sh
python3 -IB ../engineering-mode/scripts/science.py verify-differential-equations examples/problem.json examples/evidence.json
```

The [checker](scripts/check.py) verifies a maximum absolute error of at most 1/40. Tighten the tolerance to 1/41 in a separate trial. The midpoint refutes the stronger claim. See the [method](references/method.md) for the one-dimensional Poisson operator, stability proof and scope.
