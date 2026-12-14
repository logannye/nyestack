# Replay a deduction against a frozen statement

## Replay a Lean theorem

Use a trusted challenge file that pins the expected type and the definitions it depends on. Keep that file with the reviewer. Use the project's toolchain and locked dependencies in a clean, isolated environment. Treat unfamiliar proof submissions as executable code. Check the exact named declaration and transitive dependencies, including any local axioms, automation using native evaluation and imported results. Follow the project's approved axiom policy. Reject placeholders such as `sorryAx` for a completed proof.

For example, [Square.lean](../../discover-conjectures/references/Square.lean) reduces a theorem over every natural number to a finite residue check. Review that reduction separately from the 24 cases. From the directory of this skill, with the example skill installed, use its [recorded toolchain](../../discover-conjectures/references/search.md) and set `LEAN_BIN` to the pinned executable.

```sh
"$LEAN_BIN" -DwarningAsError=true --stdin < ../discover-conjectures/references/Square.lean
```

Inspect the fully elaborated theorem and `#print axioms` output. Add those checks in a reviewer-controlled copy if absent. For consequential acceptance compare the externally supplied statement and replay the proof independently following [Lean's validation guide](https://lean-lang.org/doc/reference/latest/ValidatingProofs/). A successful build alone cannot detect an author changing the question. The Python tool below checks a different, smaller logic and never executes Lean.

## Propositional problem

The problem object has exactly two fields. Supply `premises` as a list of 0–64 formulas and `goal` as one formula. Formulas are atom strings, `["bottom"]`, or lists of the form `[connective,A,B]` with connective `"and"`, `"or"` or `"imp"`. Atom names start with an ASCII letter followed by up to 31 ASCII letters, digits or underscores. Write negation as implication to bottom. Formula depth and proof depth each have a limit of 40 edges from their respective roots.

Supply evidence with exactly one field. In `{"proof": term}`, the [checker](../scripts/check.py) synthesizes a formula for the term. References use zero-based indices into the current context, starting with the frozen premises. A local hypothesis is appended only for the indicated nested proof. Sibling branches have separate contexts.

| Term | Rule |
|---|---|
| `["hyp",i]` | Use the formula at index i. |
| `["intro",A,p]` | Assume A for p alone. If p proves B, return A → B. |
| `["apply",f,p]` | Given A → B and A respectively, derive B. |
| `["pair",p,q]` | Combine proofs of A and B into A ∧ B. |
| `["left",p]`, `["right",p]` | Project the first or second conjunct. |
| `["inl",p,B]`, `["inr",A,q]` | Prove A ∨ B from a proof p of A or a proof q of B. |
| `["cases",p,l,r]` | For A ∨ B proved by p, append A for l and B for r. Require both branches to derive the same formula. |
| `["absurd",p,A]` | Derive A from a proof of bottom. |

For a proposed countermodel provide `{"counterexample":{"P":false,"Q":false,"R":false}}` with exactly the atoms in the problem and Boolean values. With the shipped premises this refutes the stronger goal R. The same assignment leaves the original goal true.

## Why the verdict follows

By induction on the term, every returned formula is derivable in its current context. A hypothesis cites an actual entry. Each constructor applies the displayed natural deduction rule to checked subterms. Implication introduction and disjunction elimination discharge only their own local assumptions. Syntactic equality with the frozen goal closes the proof. A branch proving P while the other proves Q cannot establish P by cases.

A Boolean valuation is a one-world model of intuitionistic propositional logic. Every rule preserves truth there. Thus true premises and a false conclusion refute derivability. Some nonderivable formulas, such as excluded middle in this logic, have no Boolean countermodel.

Only `verified` accepts a derivation. `refuted` requires a checked countermodel. `unresolved` means the submitted proof or countermodel failed. Invalid inputs stop with exit 2. Trust includes the JSON interpretation and the Python implementation of the rules. This is an argument for their soundness, with executable tests and no machine-checked implementation proof.
