# One Lean environment

Use [the release lock](../skills/engineering-mode/references/lean-environment.json) for current NyeStack proofs and Engine applications. The [repository marker](../lean-toolchain) selects the corresponding Elan release. The active profile uses Lean 4.37.1 and its bundled libraries. It has no external Lake packages. A new checkout needs only the matching distribution to replay the Lean library.

## Verify the environment

Run in a trusted checkout on macOS arm64 or Linux x86-64. Use the absolute path returned by Elan so that the sibling checker and Lake come from the same distribution.

```sh
LEAN_BIN="$(elan which lean)"
python3 -IB skills/engineering-mode/scripts/lean_environment.py check --root . --lean "$LEAN_BIN"
python3 -IB examples/verification/assurance/check.py --lean "$LEAN_BIN"
```

The first command compares the local lock, repository marker, target registry and both workflow downloads. It checks the released executables and the exact selected members of `lib/lean`. The manifest covers Lean objects, private and server data, intermediate representations and shared libraries. The receipt includes the platform, tool hashes, lock digest, member count and aggregate digest. It does not attest to the operating system, host loader or every file in a distribution. The workflows verify the compressed Linux archive before extraction.

The second command compiles sources in a new directory, runs the sibling kernel checker and observes the named interfaces. Run [target replay](target-replay.md) for the complete inventory and the bounded model checks. Avoid handing a compiler a different project's object cache.

## Use across projects

1. Read the lock using `python3 -IB skills/engineering-mode/scripts/lean_environment.py describe`. Match its exact digest against an independently authorized release. Compare the platform profile before compiling anything.
2. Bind the source bytes, transitive imports, namespaces, typed statement, assumptions and allowed axioms. Rebuild in an isolated directory. The Engine reader also checks the chosen provider, release history and receiving policy. A common compiler cannot grant access to a private release.
3. Check a joint import, a typed consumer and a refusal case in the receiving project. Preserve the observed declaration and proof dependencies. Keep prior results under their original identities. Issue fresh evidence after a compiler, dependency, definition or assumption changes.
4. Keep optional packages out of the active search path. The lock records an optional Mathlib revision and its eight manifest dependencies for future compatibility review. Those pins alone establish no Mathlib replay or approved import. A project needing this extension must check the full closure and its typed clients before activation.

The [optional replay procedure](../skills/engineering-mode/references/science-foundations.md#inspect-a-richer-profile) exercises selected clients against a separately prepared tree. It verifies the clean source pins, license files, complete object inventory and joint import. The caller supplies an independently approved object digest. Keep this receipt scoped to the named client, platform and provider.

## Migration evidence

The port covers 235 Lean modules. The previous and current observers reported 9,962 and 10,391 declarations respectively. They shared 9,907 names within the same modules. No retained declaration gained an axiom. For 151 names the set shrank. Each registry additionally reserves one equation lemma for `reserve` which the compiler may produce on demand.

| Comparison | Checked boundary |
| --- | --- |
| 55 absent names and 484 additions | Reviewed generated names and new helpers against the two pinned inventories. All previous modules and import edges remain. |
| 23 different elaborated signatures | Includes generated recursors, equation lemmas and pattern matching support. A shared name alone cannot establish semantic equivalence. |
| 204 public interfaces | Two canonical types changed. The [continuity checks](../examples/verification/assurance/continuity.py) recover the indexed selection theorem and the original rounding proposition under the new compiler. |
| Route evidence | The previous indexed definition and the current list-based definition admit exactly the same walks. Their cost functions agree on every input. |
| Axiom scope | Compatibility proofs are clients with separate reports. They may use standard Lean axioms even when the underlying result has an empty axiom list. |

This comparison does not prove the semantic equivalence of the compilers or of every changed implementation. The protected controller allowed one exact, forward transition after separate authorization. The current controller again requires identical compiler and observer anchors. For rollback use the complete prior release, including its registry and compiler. Preserve later evidence separately and replay affected consumers before reusing it.
