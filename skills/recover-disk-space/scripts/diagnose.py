#!/usr/bin/env python3
"""Inventory explicitly named roots without opening their files. Sizes and recent writes help
explain disk pressure; neither a size nor a directory name grants permission to delete it.
"""
import argparse
import json
import math
import os
import stat
import sys
import time
from collections import Counter
from pathlib import Path

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
EXCLUDED = frozenset((".git", ".ssh", ".gnupg", ".trash", ".trashes", ".aws", ".kube"))
ARCHIVES = (".zip", ".tar", ".tgz", ".gz", ".xz", ".bz2", ".zst", ".7z", ".dmg",
            ".iso", ".whl", ".pkg", ".part", ".crdownload")
BUILD_NAMES = frozenset(("node_modules", ".next", ".venv", "CMakeFiles", "build", "dist"))


def excluded(name):
    """Exclude sensitive names even when the filesystem accepts alternate capitalization."""
    name = name.casefold()
    return name in EXCLUDED or name == ".env" or name.startswith(".env.")


def open_directory(path):
    """Open every path component without following links, including the supplied root's parents."""
    fd = os.open("/", DIR_FLAGS)
    try:
        for part in path.parts[1:]:
            child = os.open(part, DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def mount_roots():
    """On Linux, identify same-device bind mounts that a device-number check can miss."""
    points = set()
    if sys.platform.startswith("linux"):
        with open("/proc/self/mountinfo", encoding="utf-8", errors="surrogateescape") as source:
            for line in source:
                name = line.split()[4]
                for code, char in (("040", " "), ("011", "\t"), ("012", "\n"), ("134", "\\")):
                    name = name.replace("\\" + code, char)
                points.add(Path(name))
    return points


def classify(path, targets):
    """Use familiar layouts to group file bytes once. Layout matches suggest possible causes."""
    parts = path.parts
    for i, name in enumerate(parts[:-1]):
        # Target triples can add an extra directory between Cargo's target and the profile.
        if name == "target" and {"debug", "release", "incremental", ".fingerprint"}.intersection(parts[i + 1:]):
            return "rust-target", str(Path(*parts[:i + 1]))
    for target in targets:
        if target in path.parents:
            return "rust-target", str(target)
    for i, name in enumerate(parts[:-1]):
        if name in BUILD_NAMES:
            return "build-layout", str(Path(*parts[:i + 1]))
    if path.name.lower().endswith(ARCHIVES):
        return "archive", str(path)
    if "Downloads" in parts[:-1]:
        return "download", str(path)
    return "other", str(path)


def empty_total():
    """Keep byte allocation, logical size and the recent-file subset distinguishable."""
    return dict(files=0, allocated_bytes=0, logical_bytes=0, recent_allocated_bytes=0,
                latest_mtime_ns=None)


def account(total, info, recent):
    """Include one regular file using the POSIX 512-byte st_blocks unit, even for sparse files."""
    size = info.st_blocks * 512
    total["files"] += 1
    total["allocated_bytes"] += size
    total["logical_bytes"] += info.st_size
    if recent:
        total["recent_allocated_bytes"] += size
    prior = total["latest_mtime_ns"]
    total["latest_mtime_ns"] = info.st_mtime_ns if prior is None else max(prior, info.st_mtime_ns)


def inventory(roots, device, targets, capacity, args):
    """Traverse metadata within a finite budget. Report partial observations instead of extrapolating."""
    started = time.time_ns()
    cutoff = started - int(args.recent_hours * 3600 * 10**9)
    mounts = mount_roots()
    deadline = time.monotonic() + args.max_seconds
    seen_dirs, seen_files = set(), set()
    cats, groups, skipped = {}, {}, Counter()
    rust_layout = Counter()
    visited, limit = 0, None

    def visit(parent, name, path, depth):
        """Inspect one entry relative to an open parent so a swapped symlink cannot redirect recursion."""
        nonlocal visited, limit
        if visited >= args.max_entries or time.monotonic() >= deadline:
            limit = "entries" if visited >= args.max_entries else "time"
            return
        visited += 1
        if excluded(name):
            skipped["excluded"] += 1
            return
        try:
            info = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if stat.S_ISLNK(info.st_mode):
                skipped["symlinks"] += 1
                return
            if info.st_dev != device or (depth and path in mounts):
                skipped["other_volumes"] += 1
                return
            identity = (info.st_dev, info.st_ino)
            if stat.S_ISDIR(info.st_mode):
                if identity in seen_dirs:
                    skipped["overlapping_directories"] += 1
                    return
                if depth >= 64:
                    skipped["depth_limit"] += 1
                    return
                child = os.open(name, DIR_FLAGS, dir_fd=parent)
                try:
                    current = os.fstat(child)
                    if (current.st_dev, current.st_ino) != identity:
                        skipped["errors"] += 1
                        return
                    seen_dirs.add(identity)
                    with os.scandir(child) as entries:
                        for entry in entries:
                            visit(child, entry.name, path / entry.name, depth + 1)
                            if limit:
                                break
                finally:
                    os.close(child)
            elif stat.S_ISREG(info.st_mode):
                if identity in seen_files:
                    skipped["hardlink_aliases" if info.st_nlink > 1 else "overlapping_files"] += 1
                    return
                seen_files.add(identity)
                if info.st_nlink > 1:
                    # A shared inode cannot be assigned exclusively to any one of its paths.
                    category, group = "shared-hardlinks", "(shared regular files)"
                else:
                    category, group = classify(path, targets)
                    if category == "rust-target":
                        layout = path.relative_to(group).parts[:-1]
                        profile = next((p for p in layout if p in ("debug", "release")), "other")
                        bucket = profile + ("/incremental" if "incremental" in layout else "/other")
                        rust_layout[bucket] += info.st_blocks * 512
                recent = cutoff <= info.st_mtime_ns <= started
                account(cats.setdefault(category, empty_total()), info, recent)
                account(groups.setdefault((category, group), empty_total()), info, recent)
            else:
                skipped["special_files"] += 1
        except OSError:
            skipped["errors"] += 1

    for root in roots:
        if any(excluded(part) for part in root.parts):
            skipped["excluded"] += 1
            continue
        try:
            fd = open_directory(root.parent)
        except OSError:
            skipped["errors"] += 1
            continue
        try:
            visit(fd, root.name or ".", root, 0)
        finally:
            os.close(fd)
        if limit:
            break

    def group_order(pair):
        """Display the largest allocated groups first and break equal-size ties by stable identity."""
        return -pair[1]["allocated_bytes"], pair[0]

    largest = [dict(category=k[0], path=k[1], **v)
               for k, v in sorted(groups.items(), key=group_order)[:args.top]]
    return dict(schema=1, started_ns=started, device=device, roots=list(map(str, roots)),
                cargo_targets=list(map(str, targets)), capacity=capacity, recent_hours=args.recent_hours,
                visited_entries=visited, entry_limit_reached=(limit == "entries"), scan_limit=limit,
                skipped=dict(skipped), complete=not (limit or skipped["errors"] or skipped["depth_limit"]),
                categories=cats, largest_groups=largest, rust_layout_allocated_bytes=dict(rust_layout), growth=None,
                caveat="Metadata only. Recent file size is not growth. Allocated bytes exclude directory "
                       "metadata and may share storage across clones or snapshots. Activity and "
                       "reclaimability require independent evidence.")


def compare(report, previous):
    """Compare category totals only for complete earlier scans of exactly the same scope."""
    # A mistaken snapshot path must never consume a whole archive or block reading a FIFO.
    previous = Path(os.path.abspath(previous.expanduser()))
    try:
        parent = open_directory(previous.parent)
        try:
            fd = os.open(previous.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        finally:
            os.close(parent)
        with os.fdopen(fd, "rb") as f:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > 16 * 1024**2:
                raise ValueError("snapshot must be a regular file of at most 16 MiB")
            prior = json.loads(f.read(16 * 1024**2 + 1))
    except (OSError, ValueError, RecursionError) as exc:
        report["comparison"] = "Unavailable prior snapshot: " + str(exc)
        return
    if (not isinstance(prior, dict) or not prior.get("complete") or not report["complete"] or
            any(prior.get(key) != report[key] for key in ("schema", "device", "roots", "cargo_targets")) or
            not isinstance(prior.get("started_ns"), int) or prior["started_ns"] >= report["started_ns"]):
        report["comparison"] = "Unavailable: scans were incomplete, incompatible, or out of order."
        return
    old = prior.get("categories")
    if not isinstance(old, dict) or not all(isinstance(v, dict) and type(v.get("allocated_bytes")) is int
                                            and v["allocated_bytes"] >= 0 for v in old.values()):
        report["comparison"] = "Unavailable: invalid prior category totals."
        return
    new = report["categories"]
    report["growth"] = {k: new.get(k, {}).get("allocated_bytes", 0) - old.get(k, {}).get("allocated_bytes", 0)
                        for k in sorted(old.keys() | new.keys())}
    report["comparison"] = "Net category growth in allocated bytes since the earlier complete inventory."


def main():
    """Print a bounded JSON inventory for the affected volume without modifying scanned files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path)
    parser.add_argument("--volume", required=True, type=Path, help="directory on the affected volume")
    parser.add_argument("--cargo-target", action="append", type=Path, default=[],
                        help="known custom CARGO_TARGET_DIR in the scanned roots")
    parser.add_argument("--max-entries", type=int, default=50000)
    parser.add_argument("--max-seconds", type=float, default=30, help="soft limit checked between entries")
    parser.add_argument("--recent-hours", type=float, default=48)
    parser.add_argument("--top", type=int, default=25)
    parser.add_argument("--previous", type=Path, help="prior diagnostic JSON for the same scope")
    args = parser.parse_args()
    if (args.max_entries < 1 or args.top < 1 or not math.isfinite(args.max_seconds) or args.max_seconds <= 0
            or not math.isfinite(args.recent_hours) or not 0 < args.recent_hours <= 876000):
        parser.error("expected positive scan budgets and a finite positive time window of at most 100 years")
    roots = sorted({Path(os.path.abspath(p.expanduser())) for p in args.roots})
    targets = sorted({Path(os.path.abspath(p.expanduser())) for p in args.cargo_target})
    volume = Path(os.path.abspath(args.volume.expanduser()))
    fd = open_directory(volume)
    try:
        device = os.fstat(fd).st_dev
        vfs = os.fstatvfs(fd)
        cap = dict(total_bytes=vfs.f_blocks * vfs.f_frsize, available_bytes=vfs.f_bavail * vfs.f_frsize)
    finally:
        os.close(fd)
    report = inventory(roots, device, targets, cap, args)
    if args.previous:
        compare(report, args.previous)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        sys.exit("Cannot complete disk diagnostic: " + str(exc))
