# What the target check establishes

The [target registry](../skills/engineering-mode/references/formal-targets.json) fixes the Lean build, compiled declaration shapes, per-declaration axiom ceilings, imported helper digests, bounded models, invariants, configurations and expected outcomes. It belongs to the consumer of a proof. Review its meaning against the intended contract before approving a new identity. The original harnesses continue to challenge concrete behavior. The new observer checks coverage independently of their examples.

On a pull request the [target job](../.github/workflows/target-replay.yml) verifies both parents, extracts the observer from the base and reads the combined Git tree as data. The first deployment from `c5f6d13` is a shadow qualification. It cannot attest to its own independence. The workflow uses read-only repository permission and drops to an unprivileged account for the checker subprocesses. Keep credentials, user data and publication authority out of this job. Treat the OS, released checkers and their execution environment as trusted. Account separation alone cannot contain arbitrary hostile native code. Use a disposable runner for untrusted submissions.

## Replay a trusted checkout

```sh
python3 -IB skills/engineering-mode/scripts/formal.py --revision HEAD --run rehearsal-1 \
  --lean "$LEAN_BIN" --jar "$TLC_JAR" --trusted-local --report /tmp/rehearsal-1.json
python3 -IB tests/check_target_controls.py --lean "$LEAN_BIN"
python3 -IB tests/test_target_replay.py
```

Use Lean 4.29.1 including its sibling `leanchecker`, Java 21 and the TLC 1.7.4 JAR pinned in the workflow. Choose a new report path for each attempt. Local execution is only for sources trusted to run with your account. Never accept a submitted report as an authenticated result. The observer creates results from its own children and checks the run, policy, checker, tree, names, multiplicities and expected verdicts before returning success.

The observer compiles each Lean input in a fresh module, replays it against the kernel and reads the environment from another process. It records direct constant references and collected transitive axioms. Declaration identity includes the elaborated type, universes and definition bodies. It strips metadata and bound names. Proof terms may change. The original definition remains mandatory when an alternative proof no longer asks Lean to generate a reserved equation lemma. Unlisted exports and additional axioms hold the result. Trusted imports are limited to the pinned distribution and explicitly mapped, hashed helpers reachable by simple imports. Unsupported import syntax requires review. The checker does not establish that a formal statement expresses what a person intended, that distinct definitions are equivalent, or that compiled service code implements a theorem.

For bounded exploration the observer verifies each model/configuration pair, the selected invariants and the exact completed search size. The unfenced lease must violate `FreshAtCommit` with a specific three-state trace. A timeout or an unrelated failure cannot satisfy this control. These observations cover the configured state spaces only.

Keep proof policy changes separate from implementation proposals. For a new claim, first derive the statement independently, review the definitions and hypotheses, freeze the challenge, then test a weaker substitution and an ordinary alternative. A new toolchain or an intentional replacement needs a reviewed successor. The JSON representation of the Lean expressions is specific to the pinned version. Preserve the previous report for historical comparisons.
