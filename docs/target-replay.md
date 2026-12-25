# What the target check establishes

The [target registry](../skills/engineering-mode/references/formal-targets.json) fixes the Lean build, compiled declaration shapes, per-declaration axiom ceilings, imported helper digests, bounded models, invariants, configurations and expected outcomes. It belongs to the consumer of a proof. Review its meaning against the intended contract before approving a new identity. The original harnesses continue to challenge concrete behavior. The new observer checks coverage independently of their examples.

On a pull request the [target job](../.github/workflows/target-replay.yml) verifies both parents, extracts the observer from the base and reads the combined Git tree as data. The first deployment from `c5f6d13` is a shadow qualification. It cannot attest to its own independence. The workflow uses read-only repository permission and drops to an unprivileged account for the checker subprocesses. Keep credentials, user data and publication authority out of this job. Treat the OS, released checkers and their execution environment as trusted. Account separation alone cannot contain arbitrary hostile native code. Use a disposable runner for untrusted submissions.

The [environment check](lean-environment.md) binds the compiler, checker and bundled proof libraries to the release artifacts. A change to the compiler or observer requires its own staged and independently reviewed controller transition.

## Read a complete registry

Version 1 keeps every module in the index. Version 2 keeps the same trust anchors, run table and a module map there. It adds a `parts` object mapping each full repository path to the lowercase SHA-256 of its exact bytes. A part is a JSON object containing only `version` equal to 1 and a nonempty `modules` map with the usual declarations and imports. Give a module one home across all maps.

Use `formal.tree_registry(files)` on a Git snapshot or `formal.disk_registry()` in a trusted installation. Both return the complete logical registry and a separate map of physical file digests. Reading just the index can omit required observations. Repartitioning retains the logical plan for a fixed tree and attempt, while changing a real file creates a different Git tree and requires fresh evidence.

Keep each JSON file within 1 MiB. Use one to sixteen parts under `skills/engineering-mode/references/`, named `formal-part-<name>.json`. Start the name with a lowercase letter, then use lowercase letters, digits or hyphens up to 64 characters total. Register each file as policy. The controller checks the part list, exact bytes, unambiguous ownership and preservation of earlier obligations before accepting any change. A failed check holds the entire plan.

Deploy a compatible reader first, with the version 1 data unchanged. Then review the exact successor ticket separately from the first partitioned release. Older readers reject version 2. To reopen historical work with one, restore its complete matching installation and receipt. Never remove parts to make an older reader accept a current claim.

Run `python3 -IB -m unittest discover -s tests -p test_target_replay.py` to exercise both formats, including altered declarations, duplicate names, missing files, policy changes and an unapproved split of the live module set.

## Replay a trusted checkout

```sh
python3 -IB skills/engineering-mode/scripts/formal.py --revision HEAD --run rehearsal-1 \
  --lean "$LEAN_BIN" --jar "$TLC_JAR" --trusted-local --report /tmp/rehearsal-1.json
python3 -IB tests/check_target_controls.py --lean "$LEAN_BIN"
python3 -IB tests/test_target_replay.py
```

Use Lean 4.37.1 including its sibling `leanchecker`, Java 21 and the TLC 1.7.4 JAR pinned in the workflow. Choose a new report path for each attempt. Local execution is only for sources trusted to run with your account. Never accept a submitted report as an authenticated result. The observer creates results from its own children and checks the run, policy, checker, tree, names, multiplicities and expected verdicts before returning success.

The observer compiles each Lean input in a fresh module, replays it against the kernel and reads the environment from another process. It records direct constant references and collected transitive axioms. Declaration identity includes the elaborated type, universes and definition bodies. It strips metadata and bound names. Proof terms may change. The original definition remains mandatory when an alternative proof no longer asks Lean to generate a reserved equation lemma. Unlisted exports and additional axioms hold the result. Trusted imports are limited to the pinned distribution and explicitly mapped, hashed helpers reachable by simple imports. Unsupported import syntax requires review. The checker does not establish that a formal statement expresses what a person intended, that distinct definitions are equivalent, or that compiled service code implements a theorem.

For bounded exploration the observer verifies each model/configuration pair, the selected invariants and the exact completed search size. The unfenced lease must violate `FreshAtCommit` with a specific three-state trace. A timeout or an unrelated failure cannot satisfy this control. These observations cover the configured state spaces only.

Keep proof policy changes separate from implementation proposals. For a new claim, first derive the statement independently, review the definitions and hypotheses, freeze the challenge, then test a weaker substitution and an ordinary alternative. A new toolchain or an intentional replacement needs a reviewed successor. The JSON representation of the Lean expressions is specific to the pinned version. Preserve the previous report for historical comparisons.
