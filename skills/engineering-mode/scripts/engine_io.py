"""Input and process boundary for the local Epistemic Engine reader."""

import hashlib
import json
import os
from pathlib import Path
import re
from runpy import run_path
import stat
import subprocess
import time

MIB = 1024 * 1024
LIMITS = {
    "policy": MIB,
    "frame": 16 * MIB,
    "byte_records": 4096,
    "byte_payload": 65536,
    "journal": 8 * MIB,
    "events": 2048,
    "rows": 128,
    "proof": 2 * MIB,
    "imports": 64,
    "environment": 128 * MIB,
    "seconds": 360,
}
ENVIRONMENT = run_path(str(Path(__file__).resolve().with_name("lean_environment.py")))
TOOLCHAINS = {ENVIRONMENT["VERSION"]: ENVIRONMENT["COMMIT"]}


class Refusal(ValueError):
    """Only reader-owned field names and diagnostics cross the boundary."""

    def __init__(self, field, repair):
        super().__init__(f"{field}: NYE-READ-01 no checked answer. {repair} Rerun engine_read.py read.")
        self.field = field


def require(ok, field, repair):
    if not ok:
        raise Refusal(field, repair)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def key(value):
    return sha(encode(value))


def pin(value, field):
    require(type(value) is str and re.fullmatch("[a-f0-9]{64}", value), field,
            "Supply the independently approved lowercase SHA-256 digest.")


def natural(value, field):
    require(type(value) is int and 0 <= value < 2**63, field,
            "Use a nonnegative integer below 2^63.")


def exact(obj, names, field):
    require(type(obj) is dict and set(obj) == set(names.split()), field,
            f"Supply exactly these fields ({names}).")


def decode(data, field):
    def unique(items):
        obj = dict(items)
        require(len(items) == len(obj), field, "Remove duplicate JSON keys.")
        return obj

    def reject(_):
        raise Refusal(field, "Use finite integers for all numeric fields.")

    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_float=reject,
                          parse_constant=reject)
    except Refusal:
        raise
    except (ValueError, RecursionError) as error:
        raise Refusal(field, "Restore complete, bounded UTF-8 JSON.") from error


def regular(path, limit, field):
    """Pin each directory handle before traversal. Block special files before reading bytes."""
    path = Path(path).absolute()
    parts = path.parts
    require(".." not in parts and len(parts) >= 2 and parts[0] == "/", field,
            "Use a physical path without parent steps.")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        fd = os.open("/", flags | os.O_DIRECTORY)
        try:
            for i, part in enumerate(parts[1:], 1):
                mode = flags if i == len(parts) - 1 else flags | os.O_DIRECTORY
                child = os.open(part, mode, dir_fd=fd)
                os.close(fd)
                fd = child
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= limit, field,
                    "Restore a nonempty regular file within the advertised byte limit.")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                data = stream.read(limit + 1)
            after = os.fstat(fd)
            require(len(data) == before.st_size == after.st_size and
                    before.st_mtime_ns == after.st_mtime_ns and before.st_ctime_ns == after.st_ctime_ns,
                    field, "Finish staging the immutable input and verify it again.")
            return data
        finally:
            os.close(fd)
    except OSError as error:
        raise Refusal(field, "Restore the readable regular file without symbolic links.") from error


class Inputs:
    """Retain commitments across replay, including the exact receiver policy."""

    def __init__(self):
        self.files = []

    def read(self, path, limit, field, expected=None):
        data = regular(path, limit, field)
        actual = sha(data)
        require(expected is None or expected == actual, field,
                "Restore the approved bytes or obtain a new independent checkpoint.")
        self.files.append((path, limit, field, actual))
        return data

    def recheck(self):
        for path, limit, field, digest in self.files:
            require(sha(regular(path, limit, field)) == digest, field,
                    "An input changed during verification. Start with a stable snapshot.")


def tools(lean, inputs):
    require(lean.is_absolute() and lean.name == "lean" and os.pathsep not in str(lean), "lean",
            "Specify the absolute path to the approved Lean distribution.")
    return {n: sha(inputs.read(lean.with_name(n), 128 * MIB, n)) for n in ("lean", "leanchecker")}


class Replay:
    """Only the receiver chooses tools. Run with a private home and no inherited search path."""

    def __init__(self, root, lean):
        self.root = root
        self.lean = lean
        self.deadline = time.monotonic() + LIMITS["seconds"]
        self.env = dict(HOME=str(root), TMPDIR=str(root), LEAN_NUM_THREADS="1",
                        PATH=(f"{lean.parent}:" if lean else "") + "/usr/bin:/bin", LEAN_PATH=str(root))

    def invoke(self, field, *args):
        remaining = self.deadline - time.monotonic()
        require(remaining > 0, field, "Prepare a smaller export within the replay budget.")
        try:
            with (self.root / "diagnostic").open("w+b") as log:
                result = subprocess.run(args, env=self.env, cwd=self.root, timeout=remaining,
                                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
                log.seek(0)
                output = log.read(MIB + 1)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Refusal(field, "Check the toolchain, available resources and time budget.") from error
        require(result.returncode == 0 and len(output) <= MIB, field,
                "Replay the approved verifier locally and repair the failed proof or toolchain.")
        return output

    def version(self):
        try:
            ENVIRONMENT["verify"](self.lean)
        except (ValueError, OSError) as exc:
            raise Refusal("lean.version", str(exc)) from exc
        line = self.invoke("lean.version", self.lean, "--version").decode().strip()
        for name, commit in TOOLCHAINS.items():
            if line.startswith(f"Lean (version {name}, ") and line.endswith(f", commit {commit}, Release)"):
                return name
        raise Refusal("lean.version", "Select a supported release and approve its platform-specific tools.")

    def check(self, module, source, expected):
        (self.root / (module + ".lean")).write_bytes(source)
        output = self.invoke(module, self.lean, "-j1", "-DwarningAsError=true",
                             "-o", module + ".olean", module + ".lean")
        require(output == expected, module + ".axioms",
                "Restore the exact declarations and remove undeclared axioms, output and warnings.")
        log = self.invoke(module + ".kernel", self.lean.with_name("leanchecker"), "-v", module)
        require(("replaying " + module).encode() in log.splitlines(), module + ".kernel",
                "Use the pinned sibling leanchecker to replay the complete module.")
        return sha(source)
