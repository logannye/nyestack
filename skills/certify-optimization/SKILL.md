---
name: certify-optimization
description: Establish optimality, an objective bound, infeasibility or unboundedness for a mathematical optimization problem. Check feasibility and independently justified bounds, including any relaxation gap. Replay semidefinite bounds and dual slacks.
---

# Establish the best achievable objective

For matrix inequalities use the [semidefinite certificate extension](references/semidefinite.md). Rebuild the slack from the original coefficients and check what transfers to the physical model.

Freeze the original constraints, objective direction, units, domain and required gap. Record whether the claim concerns a candidate, the optimal value, attainment or uniqueness. A single feasible point usually answers only the first question.

1. Decode into the original variables. Recheck all constraints after restoring presolve substitutions, scaling, signs, integrality and hidden application constraints. Recompute the objective independently, including offsets. For approximate arithmetic use [verify-numerics](../verify-numerics/SKILL.md) and bound the effect of rounding.
2. Seek evidence from the opposite direction. For maximization, a feasible point supplies a lower bound and a valid dual solution or relaxation supplies an upper bound. Reverse the roles for minimization. Track exact endpoints and any remaining gap. Local stationarity alone cannot establish a global guarantee in a nonconvex domain.
3. Check infeasibility by contradiction or a complete exclusion. Unboundedness needs both a reachable feasible point and a way to improve without limit. A timeout or failed candidate establishes neither.
4. For discrete search, inspect the validity of cuts and coverage of all branches with [verify-exhaustive-search](../verify-exhaustive-search/SKILL.md). Check individual exclusions with [solve-constraints](../solve-constraints/SKILL.md) where appropriate. Keep any unverified translation open.

## A fractional optimum

On a triangle, maximize the sum of three nonnegative vertex weights with each adjacent pair summing to at most one. The [evidence](examples/evidence.json) gives every vertex and every constraint multiplier weight 1/2. From this directory with the same release of `engineering-mode` alongside it, run

```sh
python3 -IB ../engineering-mode/scripts/science.py certify-optimization examples/problem.json examples/evidence.json
```

The [continuous problem](examples/problem.json) has exact value 3/2. Under binary choices the value falls to one. Selecting one vertex works, and the [Boolean proof](../solve-constraints/SKILL.md) rules out two. Preserve the domain with every bound. See the [certificate rules](references/method.md) for feasible, infeasible and unbounded cases.
