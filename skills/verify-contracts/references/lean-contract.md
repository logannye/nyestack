# Check a Lean contract and its connection to the shipped code

Choose a pure decision or algorithm with a caller who can distinguish right from wrong. Write its mathematical statement independently of the implementation and review its definitions and preconditions. Check both allowed and forbidden outcomes. A decision that always rejects can satisfy a theorem that constrains successful calls alone.

[Reserve.lean](lean/Reserve.lean) states exactly when a capacity reservation succeeds and accounts for the balance on success. It quantifies over all natural numbers, including zero and exact-capacity requests. From a scratch directory containing a copy of that file, set `LEAN_BIN` to the absolute path of the installed Lean executable for the chosen toolchain. Using the actual binary keeps a version manager from selecting or downloading a different toolchain when the working directory changes. This example was checked with Lean 4.29.1 and its standard library.

```sh
"$LEAN_BIN" -DwarningAsError=true Reserve.lean
```

The file prints the transitive axiom dependencies of `reserve_exact`. On the checked toolchain they were `propext`, `Classical.choice` and `Quot.sound`. Compare the actual output for every release-critical theorem against the project's reviewed trust assumptions. Reject `sorryAx` for a finished proof. Identify any custom axiom or dependence on native evaluation and decide whether that trusted code belongs inside the claim. Verify that the theorem and the definitions it refers to still match the approved statement. For an unreviewed agent-generated proof, the [Lean validation guide](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) also explains independent statement comparison and proof rechecking.

Keep the theorem fixed and introduce the following defect into an isolated copy.

```sh
sed 's/if requested ≤ free then/if requested < free then/' Reserve.lean > ReserveStrict.lean
"$LEAN_BIN" -DwarningAsError=true ReserveStrict.lean
```

Expect the check to fail. Confirm that the concrete proposition `reserve 3 3 = some 0` is reported false. A tactic failure alone would leave open whether the theorem was false or merely hard to prove. Recheck the unchanged file after the control.

The theorem covers the Lean definition over natural numbers. If another language implements the decision, identify the translation of inputs, results and errors. Differential checks against the executable Lean definition can expose disagreements on tested cases. A stronger claim needs a refinement proof covering the implementation. A live service also needs evidence for fixed-width arithmetic, concurrent updates and storage behavior wherever those can change the caller-visible outcome.
