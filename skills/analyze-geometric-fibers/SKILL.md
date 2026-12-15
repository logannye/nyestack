---
name: analyze-geometric-fibers
description: Test whether a property of an algebraic family survives specialization or base change. Distinguish rational points, geometric fibers and multiplicities.
---

# Locate exceptional fibers

Write the morphism X → S, the base change S′ → S and the property in question. Decide whether the target concerns the total space, a generic point of each component, every closed point or a geometric fiber over an algebraic closure. For a question about actual rational solutions, also consult [local and global obstructions](../analyze-local-global-obstructions/SKILL.md).

1. **Construct the fiber.** On an affine chart A → B at a point s, compute `B ⊗_A κ(s)` with κ(s) the residue field. Extend that field again if the statement is geometric. Retain the full ideal when testing reducedness or multiplicity. Record where denominators used in a presentation vanish.
2. **Identify the locus of the argument.** Track the opens on which every chart, rank condition and coordinate change is valid. For a hypersurface over a field, inspect the simultaneous vanishing of its equation and partial derivatives over the algebraic closure. For other presentations justify the dimension and criterion first. Use [symbolic computation](../perform-symbolic-computation/SKILL.md) to check explicit identities in the stated coefficient ring.
3. **Justify transfer.** Name the result giving openness, descent or stability under base change and check each hypothesis. If an invertible minor proves the desired property on an open set, its vanishing leaves an obligation. Try another minor or analyze that stratum directly. Test a change of characteristic that kills a derivative or integer denominator.
4. **Close the cover.** List all parameter strata, including excluded characteristics, missing charts and intersections. Distinguish failure of this argument from failure of the property. Give a witness in the stated fiber when claiming the latter.

Return the base and morphism, property, equations, stratum cover and verdict on each stratum in the [mathematics workflow](../engineering-mode/references/mathematics.md). A solo review can use one table. Parallel reviews should share one presentation and separately check that the assigned strata cover the base. Recompute the cover when the model or coefficient ring changes.

## A rank-two family

Consider x² = t over a field k. Division by a monic polynomial gives the quotient a free k[t]-basis 1, x. Each fiber algebra has dimension two over the residue field of its base point, even at a repeated root. The number of distinct geometric points can still drop.

From this skill directory run the [example](scripts/example.py) with Python 3.10 or newer.

```sh
python3 -IB scripts/example.py
```

For t = 1 over the field of five elements, the roots are 1 and 4. At t = 0 the double root is 0. At t = 2 there is no rational root, yet there are two geometric roots since the derivative 2x cannot vanish at a root. Over the field of two elements both parameter values give a double root. Here every repeated root is rational since it must be zero in odd characteristic or equal to t in the two-element field. The script checks those seven base-field parameters only.
