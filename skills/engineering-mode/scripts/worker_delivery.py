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

REVIEW_NAMESPACE = "nyestack-review-v1"


def authority(path):
    """A private controller, never a worker, supplies these public keys, claims and validity limits."""
    import base64
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_RECORD_BYTES + 1)
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("Review authority exceeds the controller limit.")
    row = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    if (type(row) is not dict or set(row) != {"version", "target", "generation", "reviewer", "key", "expires", "claims"}
            or type(row["version"]) is not int or row["version"] != 1):
        raise ValueError("Supply the exact v1 review authority with target, generation, reviewer, key, expires and claims.")
    assignment_id(row["target"])
    for field in ("generation", "expires"):
        if type(row[field]) is not int or not 0 < row[field] <= 2**63 - 1:
            raise ValueError(f"{field}: choose a positive integer in the current authority record")
    if not GUIDE_NAME.fullmatch(assignment_id(row["reviewer"])):
        raise ValueError("Use an exact lower-case reviewer ID with no wildcards.")
    key = base64.b64decode(row["key"], validate=True)
    if len(key) != 51 or not key.startswith(b"\0\0\0\x0bssh-ed25519\0\0\0\x20"):
        raise ValueError("Pin a valid Ed25519 reviewer key.")
    if type(row["claims"]) is not dict or not 1 <= len(row["claims"]) <= 256:
        raise ValueError("Assign one protected claim per routed guide, in groups of at most 256.")
    for guide, claim in row["claims"].items():
        if not GUIDE_NAME.fullmatch(guide) or type(claim) is not dict or claim.keys() != {"claim_sha256", "output"}:
            raise ValueError(f"{guide}: require a pinned claim and its exact tracked output")
        require_digest(claim["claim_sha256"], SHA256, f"{guide} claim SHA-256")
        name = assignment_id(claim["output"])
        if set(name.split("/")) & {"", ".", ".."} or "\\" in name:
            raise ValueError(f"{guide}: use a relative Git path without traversal")
    return row, hashlib.sha256(raw).hexdigest()


def canonical(statement):
    return (json.dumps(statement, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def verify_review(config, statement, signature):
    """Authenticate all claim links with an independent observer's detached signature."""
    import subprocess
    import tempfile
    if not signature.isascii() or not 1 <= len(signature) <= 2048:
        raise ValueError("Supply an armored detached signature for the exact review challenge.")
    reviewer = config["reviewer"]
    with tempfile.TemporaryDirectory() as folder:
        allowed = Path(folder) / "reviewer"
        proof = Path(folder) / "signature"
        allowed.write_text(f"{reviewer} ssh-ed25519 {config['key']}\n", encoding="ascii")
        proof.write_text(signature, encoding="ascii")
        try:
            result = subprocess.run(["ssh-keygen", "-Y", "verify", "-n", REVIEW_NAMESPACE, "-I", reviewer,
                                     "-f", str(allowed), "-s", str(proof)], input=canonical(statement),
                                    capture_output=True, timeout=10)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Review verification timed out. Keep the assignment open.") from exc
        if result.returncode != 0:
            raise ValueError("Review signature mismatch. Review the current subject and sign its fresh challenge.")


def review_statement(gate, plan, assignment, event, authority, repo):
    """Resolve outputs from the committed tree, including mode and Git identity, before asking for review."""
    config = plan["config"]
    bound = {}
    for guide in sorted(assignment["skills"]):
        claim = authority["claims"][guide]
        output = gate["result_artifact"](repo, event["result_tree"], claim["output"])
        bound[guide] = {**claim, **output}
    return {"type": REVIEW_NAMESPACE, "subject": config["subject"], "stage": config["stage"],
            "target": authority["target"], "generation": authority["generation"],
            "authority_sha256": plan["digests"]["authority"], "plan_sha256": config["gate_plan"],
            "assignment": assignment["assignment"], "worker": assignment["worker"], "outputs": bound,
            "task_sha256": assignment["task_sha256"], "expires": assignment["expires"],
            **{k: event[k] for k in ("reviewer", "verdict", "evidence_sha256", "delivery_sha256", "result_tree")}}
