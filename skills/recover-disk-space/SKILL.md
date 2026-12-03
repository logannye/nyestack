---
name: recover-disk-space
description: Respond when an agent sees a low disk space warning, ENOSPC, or a failed write due to a full local volume. Attribute recent growth in builds and downloads, automatically reclaim explicitly released disposable artifacts on that volume, and measure whether work can resume. Also use for a requested read-only storage diagnosis or to release a finished job's reproducible outputs.
---

# Recover local disk space

Help the current job resume without sacrificing the next agent's build, the user's files, or evidence someone still needs. Use the two bundled Python scripts from this skill's installation directory. They need Python 3.9 or newer on macOS or Linux. Collection also requires working system `lsof` and atomic no-replace rename support. There is no daemon, timer, or background scan. A request to explain disk use is read-only. Run automatic collection only when an agent sees a warning about the affected local volume.

## When an agent sees a warning

1. Pause your own space-intensive retry. Identify the failed path and the warning's source. Check `df -k` on its nearest existing parent. A container, CI runner, external drive, temporary directory, and home directory can have different limits. Check `df -i` where useful. An inode limit, quota, or job-size limit can require a different remedy. If you cannot identify the affected local volume, diagnose without deleting.
2. Inventory the likely producers on that volume. Start with the current worktree, known agent work directories, the actual Cargo target directory, and the relevant download destination. Pass only roots appropriate for the task. The scanner reads file metadata, skips symlinks, and has time and entry limits. If a scan is partial, narrow the next scan to a suspected directory. Keep reports with personal paths private.

   ```sh
   # SKILL_DIR is the absolute directory containing this SKILL.md.
   python3 -B "$SKILL_DIR/scripts/diagnose.py" --volume "$PWD" "$PWD" "$HOME/Downloads"
   # If Cargo uses a separate target, supply its path as both a root and a classification hint.
   python3 -B "$SKILL_DIR/scripts/diagnose.py" --volume "$PWD" "$PWD" "$CARGO_TARGET_DIR" \
     --cargo-target "$CARGO_TARGET_DIR" --recent-hours 24
   ```

3. Explain the evidence. Rank groups by **allocated** bytes, give their recent-write window, and report scan limits. In Rust work, distinguish debug, release, incremental data and repeated worktree targets. Check the project's Cargo configuration and recent job records. The [Cargo build cache reference](https://doc.rust-lang.org/cargo/reference/build-cache.html) describes where to look. A recent 4 GiB modification shows a large file was touched. To claim growth, compare complete inventories of the same roots and device using `--previous /path/to/prior.json`. To link it to a particular build or download, also match times and output paths with the responsible job. If there is only one snapshot, report the likely contributor and your uncertainty.
4. Establish what can be released. Check existing receipts and consider outputs the current agent can independently identify as finished, replaceable, and unused. Consult the job manifest, worktree ownership, build locks, open consumers and upcoming integration or rollback needs. A stale timestamp, a familiar suffix, or a large `target/` directory supplies no deletion authority.

## Give a finished artifact to the recovery queue

At a natural cleanup boundary, or during a warning, a producer can release the exact file or directory it would already be entitled to discard. Record the producer, how to reproduce or re-download the bytes, and why neither the job nor another worker needs this copy. Examples include an intermediate export from a completed run and a temporary installer downloaded by your job from a pinned source with a known checksum. For another worker's artifact, obtain its handoff or use the user's explicit designation of that artifact. User downloads whose provenance or value is unclear stay in place.

```sh
python3 -B "$SKILL_DIR/scripts/reclaim.py" stage "$CLOSED_ARTIFACT" \
  --reason "Job 184 finished. Its temporary bundle can be regenerated from the pinned inputs. No consumer uses this path."
```

Staging **moves** the artifact to a private queue on the same filesystem. The original path disappears immediately. Staging alone frees no significant space. Save the receipt ID in the job record. Before collection, an unchanged artifact can be returned if its original path is free.

```sh
python3 -B "$SKILL_DIR/scripts/reclaim.py" restore "$RECEIPT_ID"
```

Keep source, personal documents, shared build directories, unfinished downloads, unique datasets, checkpoints, backups, release packages and failure evidence out of the queue. A dedicated, closed build directory can qualify if the entire tree is disposable. The helper refuses unsupported trees, including ones containing symlinks or multiply linked files. For a tool-managed cache, use its scoped maintenance operation only when the existing workflow authorizes that exact cleanup. Never broaden a refused path into a recursive shell deletion.

## Collect and remeasure

The default queue is `~/.nyestack-recovery`. Check that its filesystem matches the warned path before applying. An explicitly configured queue can be selected with `--store /absolute/private/queue` **before** the subcommand. Use the same queue for staging, checking and restoring. Sources must be in the user's home or a supported temporary workspace on the same filesystem. If no suitable queue exists for an affected volume, leave it in diagnosis-only mode.

```sh
# Preview the queue. No artifact is deleted.
python3 -B "$SKILL_DIR/scripts/reclaim.py" check
# AFFECTED_PARENT is the existing directory on which the job reported the warning.
python3 -B "$SKILL_DIR/scripts/reclaim.py" check --warning --apply --volume "$AFFECTED_PARENT"
```

The default low-water mark is **15 GiB**. An observed warning on this volume can start recovery above 15 GiB. Either way, the collector stops at **25 GiB** free or when it runs out of eligible artifacts. It tries the largest released artifacts first, with a minimum of **128 MiB of allocated storage per artifact**. It checks each receipt against the staged tree and consults visible open handles before deleting. Collection is permanent. The producer must relinquish exclusive use and keep other same-user processes out of the private queue. A receipt and an open-handle check cannot establish future intent.

Use the helper for every queue operation. Its lock coordinates cooperating agents sharing one login. If it reports an orphan, interrupted deletion, or ambiguous identity, preserve what remains and report the receipt ID. Removing a directory tree is not atomic, and an interrupted collection may have already removed some entries.

Report the volume, free bytes before and after, what was deleted or skipped, the strongest evidence for the cause, and whether the interrupted operation has enough space for its expected peak. Snapshots, clones and concurrent writers can make measured headroom differ from summed file sizes. If space is still short, list the largest remaining candidates, their probable owners, and what would establish disposability. Preserve ambiguous files and ask for a decision only on those that matter. Retry the original job only when its own authorization and capacity requirements are satisfied.

For recurring Rust growth, follow the user's Rust build policy. Prefer authorized hosted builds, reuse the project's build directory when local compilation is authorized, and release superseded outputs at meaningful boundaries. Do not compile locally to find out whether a directory is disposable.
