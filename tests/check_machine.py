"""Reconcile all disclosed exact selectors on a trusted installation. No inference or kernel call."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import sys

ROOT = Path(__file__).resolve().parents[1]
CAP = 4096


def require(ok, where, repair):
    if not ok:
        raise ValueError(f"{where}: NYE-COMPACT-01 incomplete discovery. {repair} Rerun tests/check_machine.py.")


STREAMS = ("question", "law", "client")


def verify_page(lib, encode, result, reference, snapshot, streams, at):
    page = result["discovery"]
    require(result["schema"] == "nyestack.proof-brief/1" and result["provider"] == lib.release
            and result["scope"] == reference["scope"] and page["status"] == reference["status"] == "open"
            and page["snapshot"] == snapshot and result["state"] == "inventory" and len(encode(result)) + 1 <= CAP,
            at, "Preserve discovery scope, snapshot, provider and byte budget.")
    require(page["incomplete"] == bool(page["next"]) and page["next"].keys() <= streams.keys(), at,
            "Declare incomplete results and include continuations only for active streams.")
    for kind in STREAMS:
        if kind not in streams:
            require(kind + "s" not in page and kind + "_order" not in page, at, "Avoid duplicate stream emission.")
            continue
        count = reference[kind + "_count"]
        order = reference[kind + "_order"]
        start = streams[kind]
        visible = page[kind + "_order"]
        end = start + len(visible)
        here = at + "/" + kind
        require(page[kind + "_count"] == count == len(order) and visible == order[start:end]
                and (bool(visible) or not count) and set(visible) == page[kind + "s"].keys()
                and (kind in page["next"]) == (end < count), here,
                "Preserve counts, the ranked sequence and continuation for each stream.")
        for i in visible:
            row = page[kind + "s"][i]
            source = reference[kind + "s"][i]
            if kind == "question":
                require(row == source, here + "/" + i, "Recover the complete question and its residuals.")
            else:
                fields = ("status", "requires", "role", "scope", "excludes") if kind == "client" else (
                    "direction", "status", "limit", "requires", "guides", "goal")
                require(all(row[f] == source[f] for f in fields), here + "/" + i, "Recover all required fields.")


def compare(lib, run, encode, kind, name):
    query = dict(action="explore", **{kind: name})
    full = run(lib, SimpleNamespace(**query))
    first = run(lib, SimpleNamespace(view="brief", **query))
    reference = full["discovery"]
    page = first["discovery"]
    at = f"{kind}/{name}"
    # Some exact selectors have more than five entries. Keep the original
    # default response for measurement. Use a wider independent read for coverage.
    if any(reference[k + "_count"] > len(reference[k + "_order"]) for k in STREAMS):
        reference = run(lib, SimpleNamespace(limit=32, **query))["discovery"]
    snapshot = page["snapshot"]
    verify_page(lib, encode, first, reference, snapshot, dict.fromkeys(STREAMS, 0), at)
    for stream in page["next"]:
        current = page
        start = len(current[stream + "_order"])
        while stream in current["next"]:
            cursor = current["next"][stream]
            result = run(lib, SimpleNamespace(view="brief", cursor=cursor, **query))
            verify_page(lib, encode, result, reference, snapshot, {stream: start}, at)
            current = result["discovery"]
            start += len(current[stream + "_order"])
    return encode(full) + b"\n", encode(first) + b"\n"


def audit(skills, observe=None):
    sys.path.insert(0, str((skills / "engineering-mode/scripts").resolve(strict=True)))
    import proof_library as proof
    require(Path(proof.__file__).resolve() == Path(sys.path[0]) / "proof_library.py", "import",
            "Start a clean interpreter for each installation.")
    lib = proof.Library()
    index = lib.table("research-questions.json")
    census = {"question": index["questions"], "law": lib.entries}
    rows = {}
    for kind, names in census.items():
        for name in sorted(names):
            full, brief = compare(lib, proof.run, proof.encode, kind, name)
            if observe:
                observe(kind, name, full, brief)
            rows[kind + ":" + name] = dict(full=len(full), brief=len(brief),
                                           old=sha256(full).hexdigest(), new=sha256(brief).hexdigest())
    lib.recheck()
    return dict(provider=lib.release, selectors={k: len(v) for k, v in census.items()},
                full_bytes=sum(v["full"] for v in rows.values()), brief_bytes=sum(v["brief"] for v in rows.values()),
                max_bytes=max(v["brief"] for v in rows.values()), records_sha256=sha256(proof.encode(rows)).hexdigest(),
                scope="Initial exact-ID replies, one per selector. Expansion, model inputs and replay excluded.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--skills", type=Path, default=ROOT / "skills", help="Trusted skills root to execute")
    print(json.dumps(audit(p.parse_args().skills), sort_keys=True))
