#!/usr/bin/env python3
"""Install the portable NyeStack rule in existing Codex and Claude instructions without replacing local rules."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import difflib
import hashlib
import os
from pathlib import Path
import re
from runpy import run_path
import stat
import sys
import tempfile


TEMPLATE = Path(__file__).resolve().parents[1] / "references" / "required-instructions.md"
MARK = b"<!-- nyestack:required-"
OPEN = re.compile(rb"^<!-- nyestack:required-begin v1 (policy|import) (new|existing) (join|line) ([a-f0-9]{64}) -->\r?\n", re.M)
CLOSE = re.compile(rb"^<!-- nyestack:required-end -->(?:\r?\n|\Z)", re.M)


@dataclass(frozen=True)
class Change:
    """Store the complete preimage so both targets can be checked before any file is changed."""

    path: Path
    before: bytes | None
    after: bytes | None
    mode: int


def fingerprint(role, origin, join, body):
    """Ignore checkout newline translation but detect edited text, ownership or separator metadata."""
    return hashlib.sha256(b"\0".join((role, origin, join, body.replace(b"\r\n", b"\n")))).hexdigest().encode()


def block(role, origin, join, body, newline):
    """Render a self-identifying region which can be upgraded from an earlier intact body."""
    digest = fingerprint(role, origin, join, body)
    header = b" ".join((MARK + b"begin v1", role, origin, join, digest, b"-->"))
    return newline.join((header, body.rstrip(b"\n").replace(b"\n", newline), MARK + b"end -->", b""))


def managed_edit(before, role, body, remove):
    """Calculate an edit entirely in memory, keeping the surrounding bytes and original existence."""
    data = before or b""
    if b"\x00" in data:
        raise ValueError("instruction file contains a NUL byte")
    data.decode("utf-8")  # The clients read Markdown, so avoid treating a nontext file as an instruction.
    if MARK not in data:
        if remove:
            return before
        newline = b"\r\n" if b"\r\n" in data else b"\n"
        needs_join = bool(data and not data.endswith(b"\n"))
        return (data + (newline if needs_join else b"") +
                block(role, b"new" if before is None else b"existing",
                      b"join" if needs_join else b"line", body, newline))

    opens, closes = list(OPEN.finditer(data)), list(CLOSE.finditer(data))
    if data.count(MARK) != 2 or len(opens) != 1 or len(closes) != 1 or closes[0].start() <= opens[0].end():
        raise ValueError("ambiguous or incomplete NyeStack markers; preserve and reconcile the file manually")
    start, end = opens[0], closes[0]
    old_role, origin, join, digest = start.groups()
    region = data[start.end():end.start()]
    if old_role != role or digest != fingerprint(old_role, origin, join, region):
        raise ValueError("the owned region was edited; preserve local instructions outside the markers before updating")
    newline = b"\r\n" if start.group().endswith(b"\r\n") else b"\n"
    left, right = data[:start.start()], data[end.end():]
    if remove:
        if join == b"join":
            if not left.endswith(newline):
                raise ValueError("the recorded separator was edited")
            left = left[:-len(newline)]
        return (left + right) if left or right or origin == b"existing" else None
    return left + block(role, origin, join, body, newline) + right


def read_file(path):
    """Reject nonregular files and links, including dangling links, before reading existing bytes."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None, 0o600
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"{path} is not a regular instruction file (symlinks are never replaced)")
    return path.read_bytes(), stat.S_IMODE(info.st_mode)


def directory(raw, existing=False):
    """Resolve the selected directory, allowing missing personal roots but never replacing a directory symlink."""
    path = Path(raw).expanduser().absolute()
    if path.is_symlink() or (path.exists() and not path.is_dir()) or (existing and not path.is_dir()):
        raise ValueError(f"expected a real directory at {path}")
    return path.resolve()


def targets(root, personal, codex_only=False):
    """Identify the shared project rule or independent personal roots, including an active Codex override."""
    if personal:
        codex = directory(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        if not codex_only:
            claude = directory(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    else:
        codex = claude = directory(root, existing=True)
    files = [(codex / "AGENTS.md", b"policy")]
    if not codex_only:
        files.append((claude / "CLAUDE.md", b"policy" if personal else b"import"))
    override = codex / "AGENTS.override.md"
    text, _ = read_file(override)
    if text and text.strip():
        files.append((override, b"policy"))
    return files


def plan(root, personal, remove, codex_only=False):
    """Check every input before editing, so a conflict in either client cannot partially apply the plan."""
    rule = TEMPLATE.read_bytes().replace(b"\r\n", b"\n").rstrip(b"\n") + b"\n"
    changes = []
    for path, role in targets(root, personal, codex_only):
        before, mode = read_file(path)
        try:
            after = managed_edit(before, role, rule if role == b"policy" else b"@AGENTS.md\n", remove)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if before != after:
            changes.append(Change(path, before, after, mode))
    return changes


def write_file(path, data, mode):
    """Replace one instruction atomically, retaining its permissions, or remove only the newly owned file."""
    if data is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".nyestack-adopt-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)


def apply(changes):
    """Stop on intervening edits and roll back completed files if the second client cannot be updated."""
    done = []
    try:
        for change in changes:
            if read_file(change.path) != (change.before, change.mode):
                raise ValueError(f"{change.path} changed since previewing this transaction")
            write_file(change.path, change.after, change.mode)
            done.append(change)
    except (OSError, ValueError):
        for change in reversed(done):
            if read_file(change.path)[0] != change.after:
                raise ValueError(f"cannot roll back concurrent change to {change.path}")
            write_file(change.path, change.before, change.mode)
        raise


def main():
    """Preview by default, distinguish drift from invalid configuration, and touch files only on explicit apply/remove."""
    if sys.argv[1:2] == ["project"]:
        return run_path(str(Path(__file__).resolve().with_name("destination.py")))["main"](sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__, epilog="Use adopt.py project --help for destination controls.")
    parser.add_argument("action", choices=("preview", "apply", "check", "remove"), default="preview", nargs="?")
    parser.add_argument("--codex-only", action="store_true", help="manage only AGENTS.md and an active Codex override")
    location = parser.add_mutually_exclusive_group(required=True)
    location.add_argument("--root", help="existing project directory for AGENTS.md and the CLAUDE.md import")
    location.add_argument("--personal", action="store_true", help="use CODEX_HOME and CLAUDE_CONFIG_DIR or their defaults")
    args = parser.parse_args()
    try:
        changes = plan(args.root, args.personal, args.action == "remove", args.codex_only)
        if args.action == "preview":
            for change in changes:
                before = (change.before or b"").decode().splitlines(keepends=True)
                after = (change.after or b"").decode().splitlines(keepends=True)
                sys.stdout.writelines(difflib.unified_diff(before, after, str(change.path), str(change.path)))
        elif args.action == "check":
            for change in changes:
                print(f"missing or outdated instructions: {change.path}", file=sys.stderr)
            return int(bool(changes))
        else:
            apply(changes)
            for change in changes:
                print(f"{args.action}: {change.path}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"adopt: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
