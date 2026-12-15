---
name: analyze-local-global-obstructions
description: Check whether congruences, completions or a descent obstruction settle existence of rational or integral points. Distinguish local witnesses, compatibility and genuine global points.
---

# Test a local-to-global argument

Write the global set first. Distinguish integral points, rational points, primitive tuples and points satisfying an open condition. Record the number field, allowed denominators, model and places under consideration. A local solution after allowing division by p may be irrelevant to a requirement of integrality at p.

1. **Map the global problem to each place.** Prove that any admissible global point gives the required local point. Check real conditions and places at infinity as applicable. For projective coordinates account for scaling. The all-zero residue vector is a frequent false witness.
2. **Separate three levels.** A root modulo p, a root modulo a specified power and a compatible solution over the p-adic integers require different evidence. For a simple root show why the derivative is invertible and how one new digit solves the next congruence. Examine singular roots separately. Prove a uniform argument for unexamined primes before claiming all places.
3. **Identify the global bridge.** One impossible necessary local condition rules out a global point. If all local conditions hold, supply a global construction or state the precise local-to-global theorem and match each hypothesis. For descent, show that the classes tested cover the image of global points. A surviving class may still lack a global lift. Test whether the choice of component or parameter varies with the place.
4. **Return the strongest supported result.** Name excluded places, surviving classes, unknown lifts and residual global obligations. Substitute a proposed global point into the original model with every inequality and integrality condition. Revisit places affected by a changed model.

One agent can start with the cheapest obstruction. When splitting by place, pass the same model to each worker and reserve the generic-prime argument and compatibility check for the integrator. Use [arithmetic reductions](../prove-arithmetic-reductions/SKILL.md) for modular transformations and the [mathematics guide](../engineering-mode/references/mathematics.md) for combining the obligations.

## A different factor at different places

Consider the [intersective polynomial example discussed by Lê and Spencer](https://home.olemiss.edu/~leth/papers/intersective_polynomials_II_2.pdf#page=6)

`P(x) = (x² − 13)(x² − 17)(x² − 221)`.

No factor has a rational root. A rational square root of an integer in lowest terms must have denominator one, and the three positive integers are nonsquares. Real roots exist.

- For an odd prime outside 13 and 17, either one of 13 and 17 is a square or their product is. Indeed the nonzero squares form a subgroup of index two, since each square has two roots. At 13 use 17 ≡ 2², and at 17 use 13 ≡ 8². In each case lift the chosen **factor**. If x² ≡ a modulo pᵏ, the correction x + t pᵏ changes the next digit by 2xt modulo p, and 2x is invertible.
- For 2, start with 1² ≡ 17 modulo 8. At precision 2ᵏ with k ≥ 3, adding 2ᵏ⁻¹ to an odd x toggles the next bit of x² and preserves the lower k bits of the square. The corrected x values stabilize modulo every fixed power, giving a 2-adic root.

Combine the prime-power witnesses by the Chinese remainder theorem to solve P(x) ≡ 0 modulo any positive integer. The factors need not agree across primes. Run the [finite illustration](scripts/example.py) here.

```sh
python3 -IB scripts/example.py
```

Modulo 15 the product has four roots while each individual factor has none. The script checks moduli 1 through 120 and includes a control with an integer root. The argument above supplies the unrestricted claim.
