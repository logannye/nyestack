"""Bind a trusted controller's guide delivery to its assignment and the worker's resulting Git tree.

Keep the receipt and its parent directory under controller ownership, outside worker access.
This is an unsigned local record. A worker able to create or replace it can manufacture a claim.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat

FIELDS = {"version", "assignment", "task_sha256", "guide_sha256", "result_tree"}
MAX_RECORD_BYTES = 256 * 1024
GUIDE_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SHA256 = re.compile(r"[0-9a-f]{64}")
GIT_OID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def assignment_id(value):
    """Require a bounded, unambiguous controller identifier for matching a distinct assignment."""
    if (not isinstance(value, str) or not 1 <= len(value) <= 256 or value != value.strip()
            or not value.isprintable()):
        raise ValueError("expected a nonblank, printable assignment identifier of at most 256 characters")
    return value


def require_digest(value, pattern, label):
    """Validate a full lowercase hash and reject the zero sentinel used for an absent Git object."""
    if not isinstance(value, str) or not pattern.fullmatch(value) or not value.strip("0"):
        raise ValueError(f"invalid {label}")
    return value


def guides(value):
    """Check every named guide and its exact content hash, including optional guides actually delivered."""
    if not isinstance(value, dict):
        raise ValueError("guide_sha256 must be a mapping")
    for name, digest in value.items():
        if not isinstance(name, str) or len(name) > 64 or not GUIDE_NAME.fullmatch(name):
            raise ValueError("invalid guide name")
        require_digest(digest, SHA256, f"SHA-256 for {name}")
    return value


def validated(record):
    """Reject partial records, unknown fields and alternative schema versions before using any claims."""
    if (not isinstance(record, dict) or record.keys() != FIELDS
            or type(record["version"]) is not int or record["version"] != 1):
        raise ValueError("expected a version 1 worker-delivery record with exactly its defined fields")
    assignment_id(record["assignment"])
    require_digest(record["task_sha256"], SHA256, "task SHA-256")
    guides(record["guide_sha256"])
    require_digest(record["result_tree"], GIT_OID, "result tree object ID")
    return record


def unique_fields(pairs):
    """Reject repeated JSON keys at every level before the decoder could silently override a claim."""
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate delivery field {key!r}")
        fields[key] = value
    return fields


def write_delivery(path, assignment, task_bytes, guide_hashes, result_tree):
    """Create the controller ledger entry once after a successful worker run and exact tree resolution."""
    if not isinstance(task_bytes, bytes) or not task_bytes.strip():
        raise ValueError("expected nonblank task bytes")
    record = validated({"version": 1, "assignment": assignment,
                        "task_sha256": hashlib.sha256(task_bytes).hexdigest(),
                        "guide_sha256": guide_hashes, "result_tree": result_tree})
    encoded = (json.dumps(record, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if len(encoded) > MAX_RECORD_BYTES:
        raise ValueError("worker delivery record exceeds the size limit")
    # Exclusive creation prevents a later attempt from taking over an existing assignment receipt.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as out:
        out.write(encoded)
    return record


def read_delivery(path):
    """Read only a bounded regular receipt from the controller's trusted directory."""
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("expected a regular controller delivery record")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
            raise ValueError("delivery record changed during open")
        data = stream.read(MAX_RECORD_BYTES + 1)
    if len(data) > MAX_RECORD_BYTES:
        raise ValueError("worker delivery record exceeds the size limit")
    return validated(json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields))


def verify_delivery(path, assignment, required_hashes, head_tree):
    """Check the dispatch record against independently supplied assignment, guide hashes and PR head tree."""
    assignment_id(assignment)
    guides(required_hashes)
    require_digest(head_tree, GIT_OID, "expected head tree object ID")
    record = read_delivery(path)
    if record["assignment"] != assignment:
        raise ValueError("delivery record belongs to a different assignment")
    if record["result_tree"] != head_tree:
        raise ValueError("delivery record does not match the PR head tree")
    for name, digest in required_hashes.items():
        if record["guide_sha256"].get(name) != digest:
            raise ValueError(f"missing or incorrect guide delivery for {name}")
    return record
