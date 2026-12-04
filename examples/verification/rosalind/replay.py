"""Exercise a wheel handoff with generated archive bytes and no captured project records."""

import hashlib
import io
import json
from dataclasses import dataclass, replace
from zipfile import ZipFile, ZipInfo


TARGETS = ("linux-x64", "macos-arm64", "macos-x64")
PYTHONS = ("3.9", "3.11")
COMBINED = "combined-fixture"
PRODUCER = "fixture-build"
SMOKER = "fixture-smoke"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def payload(platform):
    data = io.BytesIO()
    with ZipFile(data, "w") as archive:
        archive.writestr(ZipInfo("demo/__init__.py", (2000, 1, 1, 0, 0, 0)), f"PLATFORM = {platform!r}\n")
    return data.getvalue()


@dataclass(frozen=True)
class Build:
    target: str
    subject: str
    issuer: str
    sha256: str
    data: bytes


@dataclass(frozen=True)
class Smoke:
    target: str
    python: str
    issuer: str
    subject: str
    sha256: str
    status: str


def evaluate(subject, builds, smokes):
    if sorted(row.target for row in builds) != sorted(TARGETS):
        return "hold-target-set"
    if any(row.subject != subject or row.issuer != PRODUCER for row in builds):
        return "hold-build-identity"
    if any(digest(row.data) != row.sha256 for row in builds):
        return "hold-wheel-bytes"
    required = sorted((target, py) for target in TARGETS for py in PYTHONS)
    if sorted((row.target, row.python) for row in smokes) != required:
        return "hold-smoke-matrix"
    expected = {row.target: row.sha256 for row in builds}
    if any(row.issuer != SMOKER or row.subject != subject or row.sha256 != expected[row.target]
           or row.status != "passed" for row in smokes):
        return "hold-smoke-observation"
    return "eligible-for-independent-review"


def main():
    builds = [Build(t, COMBINED, PRODUCER, digest(payload(t)), payload(t)) for t in TARGETS]
    smokes = [Smoke(b.target, py, SMOKER, COMBINED, digest(b.data), "passed") for b in builds for py in PYTHONS]
    cases = [
        ("valid", builds, smokes, "eligible-for-independent-review"),
        ("valid-reordered", builds[::-1], smokes[::-1], "eligible-for-independent-review"),
        ("missing-target", builds[1:], smokes, "hold-target-set"),
        ("head-only-build", [replace(builds[0], subject="head"), *builds[1:]], smokes, "hold-build-identity"),
        ("altered-bytes", [replace(builds[0], data=builds[0].data + b"!"), *builds[1:]], smokes, "hold-wheel-bytes"),
        ("missing-interpreter", builds, smokes[1:], "hold-smoke-matrix"),
        ("duplicated-smoke", builds, [smokes[1], *smokes[1:]], "hold-smoke-matrix"),
        ("wrong-wheel-in-smoke", builds, [replace(smokes[0], sha256=builds[1].sha256), *smokes[1:]], "hold-smoke-observation"),
        ("wrong-issuer", builds, [replace(smokes[0], issuer="untrusted-fixture"), *smokes[1:]], "hold-smoke-observation"),
        ("skipped-smoke", builds, [replace(smokes[0], status="skipped"), *smokes[1:]], "hold-smoke-observation"),
    ]
    results = {}
    for label, build, smoke, expected in cases:
        observed = evaluate(COMBINED, build, smoke)
        if observed != expected:
            raise ValueError(f"{label}: expected {expected}, observed {observed}. Review the handoff predicate and rerun replay.py.")
        results[label] = observed
    print(json.dumps({"scope": "Synthetic archive bytes and simulated issuer metadata. No real wheel or release authority.",
                      "cases": results}, indent=2))


if __name__ == "__main__":
    main()
