---
name: synthesize-auxiliary-lemmas
description: Find a missing invariant, induction strengthening or auxiliary construction at a blocked proof step. Test that a candidate advances the parent and survives boundary cases.
---

# Invent a useful intermediate lemma

Freeze the precise failed inference, context and goal. Work backwards from a proof of the next step assuming one missing fact. In parallel, or in a separate pass, work forwards from the available hypotheses. Compare what can be produced with what is needed. Use [conjecture discovery](../discover-conjectures/SKILL.md) if even the target pattern is unknown.

To extend verified cases, try a [cutoff lemma](../analyze-minimal-counterexamples/references/cutoffs.md). Strengthening the induction hypothesis may also strengthen the base cases. Recheck both.

1. Vary one feature at a time. Strengthen an induction hypothesis, retain a slack variable, track a conserved quantity, lift a quotient, introduce a dual witness or pass to a minimal obstruction. State the quantifiers and the smaller-instance measure.
2. Try to derive the parent with the proposed lemma as an explicit premise. Strip the goal from the premise and check whether any real work was saved. Verify the base cases, attainability and closure of the strengthened assumptions.
3. Generate legal examples separating the candidates, including a case where the new predicate holds. Shrink failures while preserving the original domain. Keep a refuted auxiliary statement separate from the original claim.
4. Rank surviving lemmas by independent plausibility, reuse and how many steps they close. Hand a precise open lemma to [theory development](../develop-mathematical-theory/SKILL.md) or [reduction planning](../plan-proof-reductions/SKILL.md).

## Find a sign-changing quantity

For the update (a,b) ↦ (b,a+b), seek a quadratic Q with Q(b,a+b) = −Q(a,b). Its square stays fixed. Run `python3 -IB scripts/example.py` here. The [search](scripts/example.py) enumerates primitive integer coefficient triples of size at most two, fixing the first nonzero sign. Four candidates satisfy the equation on the first step from (0,1), including one with two zero values. Only Q = a² + ab − b² survives the next step.

Expand Q(b,a+b) + Q(a,b). All three coefficients vanish identically, establishing the identity for arbitrary integers. Starting from (0,1), Q therefore alternates between −1 and 1. This necessary orbit condition leaves any sufficiency claim open. Give the recurrence, coefficient identity and remaining implication to the [mathematics workflow](../engineering-mode/references/mathematics.md).
