# A runtime journey through NyeStack's shipped verification tools

**Promise.** An author who edits a faulty handler can get a precise finding, use its recheck command, and obtain evidence only for the repaired candidate that was actually submitted. The product exercised here is NyeStack's public command-line tooling. The hypothetical application containing the handler is fixture data.

The [feature map](feature-map.json) ties seven actions to their public entry points and the observations a caller can use. The [driver](replay.py) launches the two checked-out programs in separate processes. It never imports their verification or message-generation logic. It starts with an empty disposable Git repository, makes a real baseline, commits a defect with valid skill trailers, and constructs a two-parent candidate. It then repairs the file through the ordinary working tree and creates a second candidate with fresh evidence.

| Step | Observable result |
|---|---|
| Inspect staged requirements | The policy maps the submitted examples/fleet Python file to the enforce-lint-rules guide and python-lint check. |
| Lint the faulty working file | NYE001 marks line 3, column 1. The message explains the cancellation risk, recommends a specific recoverable exception and supplies a rerunnable command targeting the trusted helper. |
| Submit and verify the faulty commit | The protected CLI checks the identified combined candidate and reports the same rule failure despite correctly scoped trailers. |
| Change the working copy and follow the diagnostic | The actual suggested command succeeds on the repaired worktree. An independent read of Git's index and committed blob still finds the original faulty bytes. The old combined candidate remains red. |
| Commit the change and resubmit | The gate reports the exact new head and candidate tree, the expected skill and one changed Python file passing both lint rules. Git independently confirms both parents and the expected repaired blob. |
| Challenge the observer | An actual process that exits zero with no response is rejected. A valid green receipt fails when presented for a different candidate. A later head with a byte-identical tree also cannot use that receipt as proof of its head. |

## Replay the current or original command line

From the NyeStack repository root, run the command below against the revision to be tested. It checks that the working files used for the journey match Git's committed blobs, discovers the required guide from the submitted path, drives both public programs and prints the observed commit and input digests. The test requires Python 3.10 or later and Git. Use a disposable unprivileged environment for untrusted code.

```sh
python3 -B examples/verification/runtime/replay.py .
```

The live receipt includes `entries_observed`. For each action it records the ordered script names and gate subcommands from completed invocations. The independent receipt challenge has an `observer` entry. Temporary paths, argument values and setup commands stay out of this summary. To compare the receipt with the map, run the verification suite from the repository root.

```sh
python3 -B examples/verification/verify.py
```

The suite checks action order, identity and each `entry`. Renaming a `label` is harmless. A missing or reordered command under an unchanged action ID fails. On a mismatch, inspect the actual public command, driver and map before making a correction. Preserve a promised path that has regressed and report the failure. The replay covers only this journey and does not discover new commands automatically.

For the historical baseline, use a checkout at [cd61f33](https://github.com/logannye/nyestack/tree/cd61f3377ea55f6cce6268ab88408a3489d4795d). The historical mode additionally checks five pinned digests. The [baseline receipt](results.json) predates command tracking. Historical mode preserves that output for comparison and cannot establish current command coverage. From this example directory run the following with `NYESTACK` pointing to that checkout.

```sh
set -o pipefail
python3 -B replay.py --historical "$NYESTACK" | diff - results.json
```

Both modes start a temporary Git repository with isolated configuration and synthetic commits. The observer inspects Git objects and checks the commands' output against expectations derived from the fixture. Neither needs credentials or a model turn. The local CLI journey does not cover the hosted merge authority, user traffic, or other product features.
