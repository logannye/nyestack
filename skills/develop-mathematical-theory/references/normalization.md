# Normalization and rewriting

State which expressions are legal in which contexts and list every reduction position. Fix binding, α-equivalence, conversion, reductions in type annotations, reduction under binders and any evaluation strategy. Check a concrete term where changing one position changes the successors. A deterministic evaluator sees only the steps its strategy selects.

## Identify the exact implication

Write W(t) for existence of a finite reduction to a normal form, allowing zero steps. Write S(t) for accessibility under taking immediate reducts. To establish S(t), establish S(u) for **every** permitted step t → u by well-founded reasoning. For each specification, distinguish these two claims over legal pairs (Γ,t).

- System-wide implication — (∀ Γ,t. W(t)) → (∀ Γ,t. S(t)).
- Pointwise implication — ∀ Γ,t. (W(t) → S(t)).

The second implies the first. Moving the universal quantifier under the implication asks for more. Compare the actual declaration with a [separate statement](../../verify-theorem-correspondence/SKILL.md), including whether terms that occur as types count as legal. For a concrete example inspect [the annotated pure type system statement](https://github.com/openai/math/blob/main/lean/ComparatorChallenges/TypeSystemNormalization.lean#L92-L109). Its challenge file specifies the target. The [configuration](https://github.com/openai/math/blob/main/lean/ComparatorChallenges/TypeSystemNormalization.json) names the separate solution to replay.

## Build a proof at the chosen relation

1. Prove weakening and capture-avoiding substitution at the required contexts. For example, substituting free y for x in λy.x must first rename the binder, yielding λz.y with z fresh. For indices, test a substitution crossing two binders. Include every annotation in the traversal.
2. Check substitution against each reduction and typing rule, including conversion. Establish preservation of legality, or enlarge the induction domain with an explicit bridge back. Record the sort restrictions and any assumption of unique types.
3. For reducibility candidates, specify the interpretation at each type and its dependence on environments. Prove containment in accessible terms, closure under reduction and the precise neutral expansion rule. For a function type show that application to every reducible argument gives a reducible result at the substituted codomain.
4. Prove the fundamental substitution lemma by induction on typing derivations. Handle abstraction, conversion and the admissibility of the identity environment explicitly. Identify where any system-wide hypothesis is used. An inaccessible term in an untyped example cannot refute a theorem restricted to legal terms.

## Change one reduction position

From the `develop-mathematical-theory` directory run `python3 -IB scripts/normalization.py`. The [finite example](../scripts/normalization.py) has five legal expressions A, B, T[A], T[B] and v. There are steps A → B and B → A. Either T expression can erase its annotation and become v. Allowing steps inside annotations adds T[A] ↔ T[B].

T[A] can reach v and can also loop, refuting the pointwise claim. Neither A nor B can reach any normal form, so the premise of the system-wide implication fails. Switching off annotation reduction makes T[A] strongly normalizing under that different relation. The script grows two least fixed points from the normal forms, adding a state when some successor qualifies for W and when every successor qualifies for S. On this finite graph the latter is equivalent to having no reachable cycle.

Report the calculus, scope, substitution and accessibility obligations, first missing case and any [replayed theorem](../../formalize-mathematics/SKILL.md). The finite graph supplies a quantifier test only. It makes no claim about pure type systems. See the [computer science guide](../../engineering-mode/references/computer-science.md) for adjacent decisions.
