# Verify a scientific result

Start with the smallest assertion that would change the decision. Protect it before accepting work. A worker can propose an equivalent encoding, a clever proof or a counterexample. Have a reviewer check the translation in both directions, including exceptional inputs, before accepting the encoded conclusion.

| Decision | Specialist and executable scope |
|---|---|
| Does the physical model support the claimed observable? | [Physics](physics.md) · Selection effects, dynamics, symmetries, conservation and solution bounds. |
| How do I find a proof or connect a computation to the theorem? | [Mathematical methods](mathematics.md) · Search, proof reductions and certificate lifting. |
| Does this computational claim survive a change of model or a stronger competitor? | [Theoretical computer science](computer-science.md) · Simulations, constructions, reductions and lower bounds. |
| Does this derivation prove the exact statement? | [formalize-mathematics](../../formalize-mathematics/SKILL.md) · propositional deductions, Boolean countermodels and export to Lean |
| Can these constraints hold together? | [solve-constraints](../../solve-constraints/SKILL.md) · Boolean clauses, assignment checks, resolution and small proof-producing searches |
| Is any better solution possible? | [certify-optimization](../../certify-optimization/SKILL.md) · rational linear programs with primal and dual witnesses |
| Can the exact value cross this threshold anywhere? | [certify-numerical-computation](../../certify-numerical-computation/SKILL.md) · Bernstein enclosures of univariate rational functions |
| Do these expressions agree under the stated equations? | [perform-symbolic-computation](../../perform-symbolic-computation/SKILL.md) · rational polynomial identities and ideal membership |
| How many opportunities did the campaign have to make a false discovery? | [control-statistical-error](../../control-statistical-error/SKILL.md) · one-sided binary tests across a fixed family and planned looks |
| Did every required case get checked? | [verify-exhaustive-search](../../verify-exhaustive-search/SKILL.md) · disjoint Boolean prefix partitions and exact independent recounts |
| Can a perturbation grow under switching or repeated updates? | [analyze-dynamical-systems](../../analyze-dynamical-systems/SKILL.md) · common quadratic stability for finite families of linear modes |
| Does the residual bound the actual solution error? | [verify-differential-equations](../../verify-differential-equations/SKILL.md) · polynomial candidates for a one-dimensional Dirichlet Poisson problem |
| What outcomes can this model produce under all allowed choices? | [verify-computational-models](../../verify-computational-models/SKILL.md) · finite-state probability of ever hitting a target by a deadline |

For [feedback and regulation](cybernetics.md), choose among four further specialists. Replay a single problem here or use `loop` to give them one shared system. Ordinary bundles may intentionally compare different systems.

For [interacting systems](interactions.md), use `network` to share a model across local rules, timed paths, reduction and collective outcomes. Request a transfer to check the same event on the derived quotient.

For [interconnection and resilience](resilience.md), use `resilience` to construct a delayed review queue from weighted shocks. Verify clearing and overflow under one admission rate, then test containment against every allowed shock.

For [adaptation and incentives](adaptation.md), use `adaptation` to compare hidden and disclosed rules. Check the joint updates, deviations and population change against an independent outcome.

For [organization across scales](organization.md), use `organization` to connect the held-out sweep to a moving pair, its competing mechanisms and the currents visible through a sensor.

## Replay a certificate

Install engineering-mode and each selected specialist together from the same revision. For a one-off check, use the command in the specialist’s guide. The following example uses a global Codex installation.

```sh
root="$HOME/.agents/skills"
runner="$root/engineering-mode/scripts/science.py"
example="$root/solve-constraints/examples"
python3 -IB "$runner" solve-constraints "$example/problem.json" "$example/evidence.json"
```

Use Python 3.10 or newer. Inputs are separate UTF-8 JSON objects, up to 2 MiB each, with unique keys. Use integers or exact strings such as `"-1/3"` for rational quantities. Each part can contain up to 32 decimal digits. Denominators must be positive without leading zeroes. Decimal JSON numbers, nonfinite values and unknown fields are invalid. Check each [specialist’s contract](research.md#verify-a-scientific-result) for further bounds.

| Exit | Meaning | Next action |
|---|---|---|
| 0 and verified | The specified check succeeded within its scope. | Inspect the conclusion, assumptions, identity and applicability. A verified statistical report can have zero discoveries. |
| 1 and refuted | Checked evidence contradicts the claim or submitted decision. | Preserve the witness. Confirm it is legal in the source problem. |
| 1 and unresolved | The evidence or chosen method was insufficient. | Read the reason. Obtain a stronger certificate, complete missing cases or leave the claim open. |
| 2 | Invalid input or unavailable check. | Repair the named input or installation and rerun. |

Any other failure, timeout, missing output or unexpected report blocks acceptance. A failed proof alone never establishes falsity. Keep resource and time limits around workers. Run the checker from a trusted read-only installation separate from the worker, with the original problem and independently retrieved evidence. The runner loads only named specialist modules from that installation. It does not execute worker code.

Protect the problem's raw file SHA-256 independently. Supply it with `--expect` when replaying. Use `--expect-evidence` for the original evidence file on repeat review. Record the report, the Python version, the release revision and its input, runner and checker digests. Byte changes, including whitespace, change file identity. Digests cannot authenticate an issuer or establish that an input is the intended one. Use the [verification gate](verification-gate.md) for enrolled repository obligations and the [research record](../../audit-paper-claims/references/records.md) to reopen affected claims.

## Combine results across workers

Freeze one [plan](../examples/triangle.json) with version 1 and 1–32 checks. Each has a unique lowercase ID starting with a letter and containing up to 64 letters, digits or hyphens, a supported skill and an inline problem. Give workers only their assignments and authorized evidence. Collect one [evidence object](../examples/witnesses.json) per ID. The controller runs every checker itself. Missing, extra or duplicate IDs prevent acceptance. One counterexample refutes a conjunction. Otherwise any unresolved member holds the result. Inspect every member for follow-up.

```sh
root="$HOME/.agents/skills"
dir="$root/engineering-mode"
python3 -IB "$dir/scripts/science.py" bundle "$dir/examples/triangle.json" "$dir/examples/witnesses.json"
```

Checks in a bundle establish a conjunction. They do not automatically establish implications between different encodings, shared assumptions or applicability to nature. An integrator owns those links. Require [joint evidence](../../compose-guarantees/SKILL.md) for conclusions built on more than one result.

## One graph, two optima

The three vertices of a triangle are all pairwise adjacent. How many can be selected without taking both ends of any edge?

1. **Selection.** The three negative binary clauses forbid selecting both endpoints. The positive three-way clause requires at least one vertex. Selecting the first vertex meets both conditions.
2. **Exclusion.** Three positive pair clauses require every pair to contain a selected vertex. With three vertices this is equivalent to selecting at least two. Keeping all edge exclusions makes this impossible. Replay the five resolution steps.
3. **Coverage.** Recheck that exact same exclusion by independently enumerating all eight assignments in the disjoint prefixes 0, 10 and 11. Removing 10 must hold the bundle even though the resolution still succeeds.
4. **Relaxation.** Replace binary choices by nonnegative real weights and keep each edge sum at most one. Adding all three inequalities bounds twice the total by three. Three weights of one half attain the bound. The continuous optimum is 3/2, the integer optimum is one.

For another cross-check, solve −u″ = 2 on [0,1] with zero endpoints. The exact polynomial x(1−x) and candidate 9x(1−x)/10 differ by x(1−x)/10. The [uniform error certificate](../../verify-differential-equations/examples/problem.json) gives 1/40. Independently, the [range example](../../certify-numerical-computation/examples/problem.json) bounds x(1−x) by 1/4 with equality at the midpoint. The coefficient and boundary data connect the two checks.

## Carry the result into review

In a fresh directory, use the installed layout from above and save the report only after a successful replay.

```sh
cp "$dir/examples/"*.json .
python3 -IB "$dir/scripts/science.py" bundle triangle.json witnesses.json > report.json &&
python3 -IB "$root/audit-paper-claims/scripts/check_research.py" inspect study.json
```

The [study](../examples/study.json) starts unreviewed. Check the graph translation, solver evidence, scope and actual text before approving a fingerprint. Record subsequent corrections and preserve the earlier artifacts. Neither a current fingerprint nor a named guide substitutes for replay.
