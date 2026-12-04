# Watch an independent check earn a pass

This two-minute exercise runs a tiny settings command against a temporary Git repository. You need Git and Python 3.10 or later. No credentials, remote repository, network access, or model invocation are used.

From any directory, run the [quickstart](../scripts/try_gate.py) by its path. The installed script selects the verification gate beside it. A standalone copy looks for an installed `engineering-mode` skill in the usual Codex and Claude Code skill directories. Use `--gate` to test a particular **trusted** installation.

```sh
python3 -I -B "$HOME/.agents/skills/engineering-mode/scripts/try_gate.py"
```

1. The controller enrolls a settings guarantee in the base and builds a two-parent candidate. The first decision is `hold` because no one has observed the write.
2. A deliberately broken command prints “saved” and exits successfully. The observer rejects it because no settings file appears. The actual generated application then saves a theme. A separate readback checks the stored value. The controller binds the observation to the current plan and receives `pass`.
3. On exactly the same candidate, the controller adds a backup-restore check and advances the assignment generation. The original receipt is stale and the new check is missing. The gate returns `hold`.

A successful run prints all three decisions, the checked candidate and two different plan digests. Everything created by the exercise is removed when it exits. This local demonstration trusts its own synthetic observer and identifiers. Before using receipts to make a real merge or release decision, independently authenticate the issuer and verify the observed inputs, artifact and current authority.
