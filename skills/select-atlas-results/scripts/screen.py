"""Check a private nomination against the current catalog and three independent review records."""

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

SCAN = run_path(str(Path(__file__).with_name("scan.py")))
SECTIONS = {
    "proof": ("replayed-exact", "toolchain axioms replay typed_application separating_case"),
    "priority": ("new-mathematics", "cutoff search_log nearest_source reduction_attempt residual provenance"),
    "impact": ("broad-consequence", "external_problem source before after bridge removal_test"),
}


def require(ok, field):
    if not ok:
        raise ValueError(field)


def read(folder, name, fields):
    path = folder / (name + ".json")
    raw = path.read_bytes()
    data = json.loads(raw.decode(), object_pairs_hook=SCAN["unique"])
    require(isinstance(data, dict) and set(data) == set(fields.split()), f"{path.name} field list")
    for key, value in data.items():
        if key == "open":
            require(value == [], f"{path.name}.open must have no unresolved objections")
        else:
            require(isinstance(value, str) and value.strip() and value == value.strip()
                    and value.lower() not in {"tbd", "unknown", "pending", "todo", "n/a", "?"},
                    f"{path.name}.{key} missing or unfinished")
    return data, sha256(raw).hexdigest()


def screen(catalog, folder, as_of, expected=None):
    doc, records = SCAN["load"](catalog)
    claim, identity = read(folder, "claim",
                           "snapshot id revision proposer declaration statement limits origin established")
    require(claim["snapshot"] == doc["snapshot"], "claim.json.snapshot is stale")
    key = claim["id"]
    require(key in records, "claim.json.id absent from catalog")
    record = records[key][0]
    require(record["review"] == "inspect", "claim.json.id archived, superseded or held")
    require(record["kind"] in {"Proof record", "Contribution", "Audited target", "Local theorem", "Claim"},
            "claim.json.id needs a claim or theorem record, not a supporting file or external citation")
    require(record["revision"] == claim["revision"], "claim.json.revision differs from scan")
    established = date.fromisoformat(claim["established"])
    require(established.isoformat() == claim["established"] and established <= as_of,
            "claim.json.established must use YYYY-MM-DD on or before review")
    reviewers = {claim["proposer"].casefold()}
    hashes = {"claim": identity}
    for name, (finding, fields) in SECTIONS.items():
        row, hashes[name] = read(folder, name, f"claim_sha256 support_sha256 reviewer finding objection resolution open {fields}")
        require(row["claim_sha256"] == identity, f"{name}.json.claim_sha256 refers to another claim")
        support = folder / (name + ".evidence")
        require(support.is_file() and not support.is_symlink(), f"{name}.evidence needs a local file")
        data = support.read_bytes()
        require(data.strip() and row["support_sha256"] == sha256(data).hexdigest(),
                f"{name}.evidence empty or changed since review")
        reviewer = row["reviewer"].casefold()
        require(reviewer not in reviewers, f"{name}.json.reviewer needs a separate reviewer")
        reviewers.add(reviewer)
        require(row["finding"] == finding, f"{name}.json.finding lacks the required finding")
        if name == "impact":
            require(row["before"] != row["after"], "impact.json.before and after are identical")
        if name == "priority":
            require(row["cutoff"] == as_of.isoformat(), "priority.json.cutoff differs from review date")
    review = SCAN["digest"](hashes)
    require(expected is None or review == expected, "changed review packet")
    return {"result": "complete for editorial review", "review_sha256": review, "files": hashes,
            "scope": "structure and byte identity only, no scientific verdict or permission to publish"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("case", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True, help="review cutoff YYYY-MM-DD")
    parser.add_argument("--expect", help="previously accepted review_sha256 to recheck")
    args = parser.parse_args()
    try:
        print(json.dumps(screen(args.catalog, args.case, args.as_of, args.expect), indent=2))
    except (ValueError, KeyError, OSError, TypeError, EOFError, RecursionError) as exc:
        parser.error(f"{args.case}: SELECT001 hold nomination ({exc}). Reopen the affected review with "
                     "current inputs per references/selection.md and rerun screen.py.")


if __name__ == "__main__":
    main()
