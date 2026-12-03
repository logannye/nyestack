#!/usr/bin/env python3
"""Stage explicitly released build artifacts for pressure-triggered cleanup on a POSIX volume.

The private queue separates a producer's decision to relinquish an artifact from deletion.
A collection pass never finds deletion targets by searching the user's project directories.
"""

import argparse
import contextlib
import ctypes
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time
import uuid

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
NOFOLLOW = os.O_NOFOLLOW | os.O_NONBLOCK
MARKER = ".nyestack-recovery-v1"
SIGNATURE = b"NyeStack artifact release queue v1\n"
MIB, GIB = 1024 ** 2, 1024 ** 3
ID = re.compile(r"[0-9a-f]{32}\Z")
PROTECTED = {".git", ".svn", ".hg", ".ssh", ".gnupg", ".aws", ".kube", ".codex",
             ".agents", ".env", ".trash", "cargo.toml", "pyproject.toml", "package.json"}
MAX_RECORD = 16384


class Refused(ValueError):
    """Signal a safety check that prevented an operation."""


@contextlib.contextmanager
def opened(path, flags, mode=0o600, parent=None):
    """Keep a directory or file identity anchored until the surrounding operation finishes."""
    fd = os.open(path, flags, mode, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def private_file(fd):
    """Allow metadata only from a single-link private regular file owned by this user."""
    st = os.fstat(fd)
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or
            st.st_nlink != 1 or st.st_mode & 0o077):
        raise Refused("invalid queue metadata ownership, permissions or file type")


def write_once(fd, name, data):
    """Create and sync new metadata without following or overwriting another directory entry."""
    if len(data) > MAX_RECORD:
        raise Refused("metadata exceeds maximum size")
    with opened(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY | NOFOLLOW, parent=fd) as out:
        with os.fdopen(os.dup(out), "wb") as stream:
            stream.write(data)
        os.fsync(out)


def read_private(fd, name):
    """Bound metadata reads so corrupt entries cannot trigger unlimited allocation or block."""
    with opened(name, os.O_RDONLY | NOFOLLOW, parent=fd) as inp:
        private_file(inp)
        with os.fdopen(os.dup(inp), "rb") as stream:
            data = stream.read(MAX_RECORD + 1)
        if len(data) > MAX_RECORD:
            raise Refused("metadata exceeds maximum size")
        return data


def overlaps(a, b):
    """Veto directory overlap even when a case-insensitive filesystem accepts alternate spelling."""
    a, b = folded(a), folded(b)
    return a == b or a in b.parents or b in a.parents


def folded(path):
    """Use case folding for safety vetoes only. All filesystem operations use the actual spelling."""
    return Path(str(path).casefold())


def canonical_leaf(raw):
    """Reject redirects in ancestors except for macOS's standard /tmp and /var aliases."""
    raw = Path(raw).expanduser().absolute()
    if ".." in raw.parts or not raw.name:
        raise Refused("parent traversal or filesystem root is not an artifact or queue")
    parent = raw.parent.resolve(strict=True)
    if parent != raw.parent:
        if not (sys.platform == "darwin" and raw.parts[1] in ("tmp", "var") and
                parent == Path("/private").joinpath(*raw.parent.parts[1:])):
            raise Refused("redirected path ancestor")
    return parent / raw.name


def mounted_within(path, mountinfo=None):
    """Detect mountpoints including same-device Linux bind mounts before entering an artifact."""
    if os.path.ismount(path):
        return True
    if sys.platform != "linux" and mountinfo is None:
        # Darwin supplies device boundaries during descriptor-relative traversal.
        return False
    seen = False
    with open(mountinfo or "/proc/self/mountinfo", "rb") as stream:
        for line in stream:
            fields = line.split()
            if len(fields) < 10 or b"-" not in fields[6:]:
                raise Refused("unrecognized mount table format")
            point = re.sub(rb"\\([0-7]{3})", unescape_mount_char, fields[4])
            target = Path(os.fsdecode(point))
            if not target.is_absolute():
                raise Refused("unrecognized mountpoint")
            seen = True
            if target == path or path in target.parents:
                return True
    if not seen:
        raise Refused("empty mount table")
    return False


def unescape_mount_char(match):
    """Decode the octal escapes Linux uses for whitespace and backslashes in mount paths."""
    return bytes([int(match[1], 8)])


def mount_id(fd):
    """Compare opened directories by Linux mount ID to catch mounts added after preflight."""
    if sys.platform == "linux":
        with open("/proc/self/fdinfo/%d" % fd, "rb") as stream:
            for line in stream:
                if line.startswith(b"mnt_id:"):
                    fields = line.split()
                    if len(fields) == 2:
                        return int(fields[1])
                    break
        raise Refused("file descriptor mount ID unavailable")
    return None


def verify_file_mount(parent, name, info):
    """On Linux pin the file without reading it and reject a separate same-device bind mount."""
    if sys.platform == "linux":
        if not hasattr(os, "O_PATH"):
            raise Refused("file mount inspection unavailable")
        with opened(name, os.O_PATH | os.O_NOFOLLOW, parent=parent) as child:
            if node(os.fstat(child)) != info or mount_id(child) != mount_id(parent):
                raise Refused("file identity or mount changed")


@contextlib.contextmanager
def queue(location):
    """Open only a protected queue and serialize staging, restore and collection under one lock."""
    path = canonical_leaf(location)
    if path.is_symlink():
        raise Refused("store cannot be a symlink")
    if (folded(path) == folded(Path.home().resolve()) or path == Path(path.anchor) or
            any(part.casefold() in PROTECTED for part in path.parts)):
        raise Refused("store must have a dedicated directory")
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        pass
    with opened(path, DIR) as fd:
        st = os.fstat(fd)
        if st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise Refused("store must be owned by this user with mode 0700")
        names = set(os.listdir(fd))
        if not names:
            write_once(fd, MARKER, SIGNATURE)
        if read_private(fd, MARKER) != SIGNATURE:
            raise Refused("unrecognized store")
        with opened(".lock", os.O_RDWR | os.O_CREAT | NOFOLLOW, parent=fd) as lock:
            private_file(lock)
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Refused("store is busy")
            yield path, fd


def source_checks(path, store, existing):
    """Keep originals, active working directories, repository roots and personal collections out."""
    home = Path.home().resolve()
    temps = (Path(os.getenv("TMPDIR", "/tmp")).resolve(), Path("/tmp").resolve())
    lower = folded(path)
    reserved = [folded(x) for x in (home, Path.cwd().resolve(), *temps)]
    if (not path.name or len(path.parts) <= 2 or overlaps(path, store) or
            any(lower == root or lower in root.parents for root in reserved)):
        raise Refused("unsafe source or overlap with queue or active working directory")
    for special in ("Documents", "Desktop", "Downloads", "Library", "Pictures", "Movies",
                    "Music", "Workspaces", "Projects", "dev"):
        if lower == folded(home / special):
            raise Refused("whole personal or workspace directory cannot be staged")
    if folded(home / "Library") in lower.parents or any(x in PROTECTED or x.startswith(".env.") for x in lower.parts):
        raise Refused("protected data or project metadata path")
    if existing and not any(path.is_relative_to(root) for root in (home, *temps)):
        raise Refused("source must be inside this user's home or temporary workspace")
    if existing:
        # Require disk spelling for every component so Unicode and case aliases cannot hide tracked inputs.
        base = max((root for root in (home, *temps) if path.is_relative_to(root)), key=path_depth)
        for part in path.relative_to(base).parts:
            with os.scandir(base) as entries:
                if not any(entry.name == part for entry in entries):
                    raise Refused("source path must use the on-disk spelling of each component")
            base = base / part
        # Explicitly redirected repositories can lie outside normal Git discovery entirely.
        if any(k in os.environ for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR")):
            raise Refused("redirected Git repository. Inspect the original in its ordinary worktree")
        for parent in path.parents:
            if any(os.path.lexists(parent / marker) for marker in (".hg", ".svn")):
                raise Refused("cannot verify tracked files in this version-control system")
            if os.path.lexists(parent / ".git"):
                # Ignore patterns alone do not establish disposability. Tracked files always block staging.
                git = shutil.which("git", path="/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin")
                if not git:
                    raise Refused("git unavailable to check tracked source")
                # A caller's alternate index must never hide real tracked inputs.
                env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
                prefix = [git, "-C", str(parent)]
                relative = ":(literal,icase)" + str(path.relative_to(parent))
                check = subprocess.run(prefix + ["ls-files", "--cached", "--", relative],
                                       env=env, capture_output=True, timeout=30)
                if check.returncode or check.stdout or check.stderr:
                    raise Refused("tracked source or incomplete git check")
                head = subprocess.run(prefix + ["rev-parse", "--verify", "--quiet", "HEAD^{tree}"],
                                      env=env, capture_output=True, timeout=30)
                if head.returncode == 0 and not head.stderr:
                    # An empty index match still permits a staged removal of something in the last commit.
                    tree = subprocess.run(prefix + ["diff", "--cached", "--no-ext-diff", "--no-textconv",
                                                    "--name-only", "HEAD", "--", relative],
                                          env=env, capture_output=True, timeout=30)
                    if tree.returncode or tree.stdout or tree.stderr:
                        raise Refused("source in committed tree or incomplete git check")
                elif head.returncode == 1 and not head.stderr:
                    # A new repo has no first commit. Verify its HEAD points to an absent branch.
                    branch = subprocess.run(prefix + ["symbolic-ref", "--quiet", "HEAD"],
                                            env=env, capture_output=True, timeout=30)
                    if branch.returncode or branch.stderr or not branch.stdout.startswith(b"refs/heads/"):
                        raise Refused("unable to verify repository HEAD")
                    present = subprocess.run(prefix + ["show-ref", "--verify", "--quiet",
                                                       os.fsdecode(branch.stdout.rstrip(b"\n"))],
                                             env=env, capture_output=True, timeout=30)
                    if present.returncode != 1 or present.stderr:
                        raise Refused("unresolved repository HEAD")
                else:
                    raise Refused("unable to check committed tree")
                break


def path_depth(path):
    """Choose the closest permitted root for a bounded ancestor spelling check."""
    return len(path.parts)


def idle(path):
    """Consult visible open handles before a move or deletion. Ambiguous inspections veto the action."""
    binary = shutil.which("lsof", path="/usr/sbin:/usr/bin:/sbin:/bin")
    if not binary:
        raise Refused("cannot establish inactivity without lsof")
    selector = ["+D", str(path)] if path.is_dir() else ["--", str(path)]
    run = subprocess.run([binary, "-nP", "-F", "p", *selector], capture_output=True, timeout=30)
    if run.stdout or run.returncode == 0:
        raise Refused("artifact has visible open handles")
    if run.returncode != 1 or run.stderr:
        raise Refused("open-handle inspection inconclusive")


def node(st):
    """Record immutable identity and mutation-sensitive metadata without reading large payloads."""
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_blocks)


def inspect(parent, name, device, prefix="", records=None):
    """Inventory a closed object by descriptor, rejecting cross-device, shared or special entries."""
    if records is None:
        records = {}
    st = os.stat(name, dir_fd=parent, follow_symlinks=False)
    info = node(st)
    if (st.st_dev != device or st.st_uid != os.getuid() or name.casefold() in PROTECTED or
            name.casefold().startswith(".env.") or len(records) >= 250000):
        raise Refused("artifact crosses an ownership, mount, protected-name or inventory boundary")
    records[prefix] = info
    if stat.S_ISDIR(st.st_mode):
        with opened(name, DIR, parent=parent) as child:
            if node(os.fstat(child)) != info or mount_id(child) != mount_id(parent):
                raise Refused("directory changed during inspection")
            for sub in os.listdir(child):
                inspect(child, sub, device, prefix + "/" + sub, records)
            if node(os.fstat(child)) != info:
                raise Refused("directory changed during inspection")
    elif not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        raise Refused("only owned regular files with one link and ordinary directories can be released")
    else:
        verify_file_mount(parent, name, info)
    return records


def digest(records):
    """Hash sorted relative names and metadata so edits and renames invalidate the release receipt."""
    hasher = hashlib.sha256()
    for name in sorted(records):
        hasher.update(json.dumps([name, records[name]], ensure_ascii=True).encode("ascii") + b"\n")
    return hasher.hexdigest()


def exclusive_move(srcfd, src, dstfd, dst):
    """Use the kernel's no-replace rename to avoid clobbering a re-created original during restore."""
    libc = ctypes.CDLL(None, use_errno=True)
    name, flag = ("renameatx_np", 4) if sys.platform == "darwin" else ("renameat2", 1)
    fn = getattr(libc, name, None)
    if fn is None:
        raise Refused("atomic no-replace rename unavailable on this platform")
    fn.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    if fn(srcfd, os.fsencode(src), dstfd, os.fsencode(dst), flag) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def stage(store, fd, args):
    """Transfer a producer-released artifact by rename and publish its receipt after verification."""
    path = canonical_leaf(args.path)
    if not args.reason.strip() or len(args.reason.encode("utf-8")) > 1000:
        raise Refused("provide a short, explicit regenerability and inactivity reason")
    source_checks(path, store, True)
    if mounted_within(path):
        raise Refused("mounted artifact or nested mount")
    token = uuid.uuid4().hex
    name = token + ".payload"
    device = os.fstat(fd).st_dev
    with opened(path.parent, DIR) as parent:
        original_parent = os.fstat(parent)
        before = inspect(parent, path.name, device)
        idle(path)
        exclusive_move(parent, path.name, fd, name)
        try:
            after = inspect(fd, name, device)
            # Renaming the root may change its ctime. Every other fact must agree across the move.
            expected_root = list(before[""])
            expected_root[7] = after[""][7]
            before[""] = tuple(expected_root)
            if before != after:
                raise Refused("artifact changed during handoff")
            receipt = dict(version=1, id=token, source=str(path), reason=args.reason,
                           parent_dev=original_parent.st_dev, parent_ino=original_parent.st_ino,
                           staged_at_ns=time.time_ns(), tree_sha256=digest(after),
                           allocated_bytes=sum(x[8] * 512 for x in after.values()))
            write_once(fd, token + ".receipt.json", json.dumps(receipt).encode())
        except Exception:
            # In particular a full filesystem might reject the receipt. Never collect that orphan.
            try:
                exclusive_move(fd, name, parent, path.name)
            except Exception as undo_error:
                raise Refused("handoff failed. Retained orphan %s for manual recovery (%s)" % (token, undo_error))
            raise
    return dict(receipt, status="staged")


def receipt_for(fd, token):
    """Require a recognized receipt with bounded fields and an ID matching its filename."""
    if not ID.fullmatch(token):
        raise Refused("invalid receipt ID")
    data = json.loads(read_private(fd, token + ".receipt.json"))
    if (not isinstance(data, dict) or data.get("id") != token or data.get("version") != 1 or
            not isinstance(data.get("tree_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", data["tree_sha256"]) or
            type(data.get("allocated_bytes")) is not int or data["allocated_bytes"] < 0 or
            type(data.get("parent_dev")) is not int or type(data.get("parent_ino")) is not int or
            not isinstance(data.get("source"), str) or not os.path.isabs(data["source"]) or
            not isinstance(data.get("reason"), str) or type(data.get("staged_at_ns")) is not int):
        raise Refused("malformed release receipt")
    return data


def checked_tree(fd, token, receipt):
    """Identify the current payload by all enrolled names and metadata, never by size alone."""
    records = inspect(fd, token + ".payload", os.fstat(fd).st_dev)
    if (digest(records) != receipt["tree_sha256"] or
            sum(x[8] * 512 for x in records.values()) != receipt["allocated_bytes"]):
        raise Refused("staged artifact changed and no longer matches its release")
    return records


def restore(store, fd, args):
    """Return an unchanged payload to its recorded source only if the destination is still absent."""
    receipt = receipt_for(fd, args.id)
    checked_tree(fd, args.id, receipt)
    original = Path(receipt["source"])
    if canonical_leaf(original) != original:
        raise Refused("original parent is now redirected")
    source_checks(original, store, False)
    with opened(original.parent, DIR) as parent:
        identity = os.fstat(parent)
        if (identity.st_dev, identity.st_ino) != (receipt["parent_dev"], receipt["parent_ino"]):
            raise Refused("original parent directory has been replaced")
        exclusive_move(fd, args.id + ".payload", parent, original.name)
    os.unlink(args.id + ".receipt.json", dir_fd=fd)
    return {"status": "restored", "id": args.id, "source": str(original)}


def erase(parent, name, records, progress, prefix=""):
    """Visit only previously verified entries, rechecking identity immediately before each removal."""
    info = node(os.stat(name, dir_fd=parent, follow_symlinks=False))
    if records.get(prefix) != info:
        raise Refused("object changed during cleanup. Remaining entries retained")
    if stat.S_ISDIR(info[2]):
        with opened(name, DIR, parent=parent) as child:
            if node(os.fstat(child)) != info or mount_id(child) != mount_id(parent):
                raise Refused("directory changed during cleanup")
            names = os.listdir(child)
            # New names are not in this inventory and must never be removed.
            if any(prefix + "/" + sub not in records for sub in names):
                raise Refused("unreleased contents found during cleanup")
            for sub in names:
                erase(child, sub, records, progress, prefix + "/" + sub)
            if node(os.stat(name, dir_fd=parent, follow_symlinks=False))[:2] != info[:2]:
                raise Refused("directory identity changed during cleanup")
            os.rmdir(name, dir_fd=parent)
    else:
        verify_file_mount(parent, name, info)
        os.unlink(name, dir_fd=parent)
    progress["removed_entries"] += 1
    progress["removed_allocated_bytes_estimate"] += info[8] * 512


def available(fd):
    """Measure user-available filesystem bytes, independently of estimated reclaimable size."""
    stats = os.fstatvfs(fd)
    return stats.f_bavail * (stats.f_frsize or stats.f_bsize)


def check(store, fd, args):
    """Preview on demand. Under pressure collect the largest verified releases until capacity recovers."""
    low, recover, minimum = args.low_gib * GIB, args.recover_gib * GIB, args.min_mib * MIB
    if not all(math.isfinite(x) for x in (low, recover, minimum)) or not (0 < low < recover and minimum > 0):
        raise Refused("thresholds must be finite, minimum size positive, and 0 < low < recover")
    device = os.fstat(fd).st_dev
    volume = getattr(args, "volume", None)
    if args.apply and args.warning and not volume:
        raise Refused("warning-triggered deletion requires --volume with an existing path on the warned filesystem")
    if volume is not None and os.stat(volume).st_dev != device:
        raise Refused("warned path and recovery queue are on different devices")
    start = available(fd)
    pressure = start < low or (args.warning and start < recover)
    out = dict(status="healthy", device=device, available_before_bytes=start, available_after_bytes=start,
               candidates=[], deleted=[], skipped=[], source="warning" if args.warning else "threshold")
    # A stale warning on a now-healthy volume needs no payload traversal.
    if args.apply and not pressure:
        return out
    names = set(os.listdir(fd))
    receipts = []
    known = {MARKER, ".lock"}
    for name in sorted(names):
        if name.endswith(".receipt.json"):
            token = name[:-len(".receipt.json")]
            known.add(name)
            try:
                receipt = receipt_for(fd, token)
                if token + ".payload" not in names:
                    raise Refused("missing payload")
                known.add(token + ".payload")
                if receipt["allocated_bytes"] >= minimum:
                    receipts.append(receipt)
                else:
                    out["skipped"].append({"id": token, "reason": "below minimum allocated size"})
            except (OSError, ValueError, RecursionError) as error:
                out["skipped"].append({"id": token, "reason": str(error)})
    for name in sorted(names - known):
        out["skipped"].append({"name": name, "reason": "unrecognized or orphaned entry"})
    # Prefer larger releases. For equal sizes reclaim the older producer handoff first.
    for receipt in sorted(receipts, key=priority):
        if args.apply and available(fd) >= recover:
            break
        token = receipt["id"]
        progress = {"removed_entries": 0, "removed_allocated_bytes_estimate": 0}
        try:
            payload = store / (token + ".payload")
            if mounted_within(payload):
                raise Refused("mounted payload or nested mount")
            records = checked_tree(fd, token, receipt)
            row = {k: receipt[k] for k in ("id", "source", "reason", "allocated_bytes")}
            if args.apply:
                idle(payload)
                if available(fd) >= recover:
                    break
                erase(fd, token + ".payload", records, progress)
                os.unlink(token + ".receipt.json", dir_fd=fd)
                out["deleted"].append(row)
            out["candidates"].append(row)
        except (OSError, ValueError, subprocess.SubprocessError, RecursionError) as error:
            row = {"id": token, "reason": str(error)}
            if progress["removed_entries"]:
                row.update(partially_consumed=True, **progress)
            out["skipped"].append(row)
    out["available_after_bytes"] = available(fd)
    out["status"] = ("dry_run" if not args.apply else "recovered" if out["available_after_bytes"] >= recover
                     else "exhausted")
    return out


def priority(receipt):
    """Rank released artifacts by estimated allocated bytes, then by handoff time."""
    return -receipt["allocated_bytes"], receipt["staged_at_ns"]


def main():
    """Dispatch queue operations and gate collection on --apply and measured headroom."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", default=str(Path.home() / ".nyestack-recovery"))
    actions = parser.add_subparsers(dest="command", required=True)
    release = actions.add_parser("stage", help="move an explicitly released, inactive artifact")
    release.add_argument("path")
    release.add_argument("--reason", required=True, help="why it is inactive and safely reproducible")
    undo = actions.add_parser("restore", help="restore an unchanged staged artifact if its original name is free")
    undo.add_argument("id")
    run = actions.add_parser("check", help="preview verified queue entries, or collect under pressure")
    run.add_argument("--apply", action="store_true")
    run.add_argument("--warning", action="store_true", help="confirmed warning on this volume (keeps the recovery cap)")
    run.add_argument("--volume", help="existing path on the warned filesystem (must match the queue device)")
    run.add_argument("--low-gib", type=float, default=15)
    run.add_argument("--recover-gib", type=float, default=25)
    run.add_argument("--min-mib", type=float, default=128)
    args = parser.parse_args()
    try:
        with queue(args.store) as (store, fd):
            reply = {"stage": stage, "restore": restore, "check": check}[args.command](store, fd, args)
        print(json.dumps(reply))
        return 0
    except (OSError, ValueError, subprocess.SubprocessError, RecursionError) as error:
        print(json.dumps({"status": "refused", "error": str(error)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
