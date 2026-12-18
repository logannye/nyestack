"""Prepare an optional private Atlas packet and compare its readback. No submissions or code execution."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

SCHEMA = "nyestack.discovery/1"
CONTEXT = "project name claim scope assumptions toolchain axioms".split()
DIGEST = re.compile("[a-f0-9]{64}")
EVIDENCE = (
    "formal theorem",
    "conditional deduction",
    "finite computation",
    "simulation",
    "empirical observation",
    "conjecture",
    "counterexample",
    "verification outcome",
    "open question",
)
NEEDS = (
    "mathematical",
    "formalization",
    "bridge",
    "experiment",
    "calibration",
    "implementation",
    "replay",
    "interpretation",
)


def check(condition, where, problem, repair):
    if not condition:
        raise ValueError(f"{where} | {problem}. Keep this record pending. {repair}")


def unique(pairs):
    data = dict(pairs)
    check(
        len(data) == len(pairs),
        "JSON",
        "duplicate key",
        "Remove the repeated field and check again.",
    )
    return data


def read(path, limit=256 * 1024):
    # File names come from the operator. No field inside a file can request another read.
    path = path.absolute()
    check(
        path == path.resolve() and stat.S_ISREG(path.lstat().st_mode),
        path,
        "expected a regular file without redirects",
        "Pass the original absolute file path.",
    )
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    check(
        len(raw) <= limit,
        path,
        "input too large",
        f"Split the batch below {limit} bytes.",
    )
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeError, ValueError) as exc:
        raise ValueError(f"{path} | {exc}. Restore one UTF-8 JSON object and retry.") from exc
    check(type(value) is dict, path, "expected an object", "Review the JSON structure.")
    return value, sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def subject(entry):
    check(
        type(entry.get("version")) is int and entry["version"] == 1 and set(CONTEXT) <= entry.keys(),
        "entry",
        "missing v1 statement context",
        "Fill in a current Atlas entry template.",
    )
    return digest([entry[field] for field in CONTEXT])


def array(data, field, path):
    items = data.get(field, [])
    check(
        type(items) is list and len(items) <= 1000,
        f"{path}.{field}",
        "expected an array",
        "Supply at most 1000 items.",
    )
    return items


def fields(item, expected, path):
    check(
        type(item) is dict and set(item) == set(expected.split()),
        path,
        "missing or extra fields",
        "Supply exactly " + expected + ".",
    )


def labels(items, path, columns):
    names = set()
    for i, item in enumerate(items):
        key = f"{path}[{i}]"
        fields(item, columns, key)
        name = item["key"]
        check(
            type(name) is str and re.fullmatch("[a-z0-9][a-z0-9.-]{0,70}", name) and name not in names,
            key,
            "duplicate or invalid local identifier",
            "Use a unique short lowercase key.",
        )
        names.add(name)
    return names


def pins(entry, field):
    result = {}
    for i, pin in enumerate(array(entry, field, "entry")):
        path = f"entry.{field}[{i}]"
        fields(pin, "path sha256", path)
        key = pin["path"]
        check(
            type(key) is str
            and key
            and key not in result
            and type(pin["sha256"]) is str
            and DIGEST.fullmatch(pin["sha256"]),
            path,
            "invalid file pin",
            "Supply a distinct path with its lowercase SHA-256.",
        )
        result[key] = pin["sha256"]
    return result


def description(value, path):
    check(
        type(value) is str and 0 < len(value) <= 2048 and value == value.strip() and value.isprintable(),
        path,
        "invalid description",
        "Use one line of plain text up to 2048 characters.",
    )


def packet(entry, plan):
    version = subject(entry)
    allowed = {"evidence", "terms", "needs", "routes", "captures"}
    check(
        plan.keys() <= allowed and plan.get("evidence") in EVIDENCE,
        "plan.evidence",
        "unsupported structure or evidence class",
        "Use a documented class and optional terms, needs, routes or captures.",
    )
    terms = array(plan, "terms", "plan")
    check(
        all(type(t) is str and t.strip() for t in terms) and len(terms) == len(set(terms)),
        "plan.terms",
        "invalid or repeated term",
        "Pick distinct keys from the local concept list.",
    )
    needs = array(plan, "needs", "plan")
    routes = array(plan, "routes", "plan")
    names = labels(needs, "needs", "key kind statement check")
    labels(routes, "routes", "key needs uses note")
    for need in needs:
        for label in ("statement", "check"):
            description(need[label], "needs." + need["key"] + "." + label)
        check(
            need["kind"] in NEEDS,
            need["key"],
            "unknown requirement kind",
            "Choose " + ", ".join(NEEDS) + ".",
        )
    sources = pins(entry, "sources")
    receipts = pins(entry, "receipts")
    covered = set()
    for route in routes:
        label = route["key"]
        description(route["note"], "routes." + label + ".note")
        refs = array(route, "needs", label)
        uses = array(route, "uses", label)
        check(
            (refs or uses)
            and all(type(x) is str and x in names for x in refs)
            and len(set(refs)) == len(refs),
            label,
            "empty route or invalid requirement",
            "Name distinct local needs or include a checked use.",
        )
        covered.update(refs)
        seen = set()
        for i, use in enumerate(uses):
            path = f"routes.{label}.uses[{i}]"
            fields(use, "provider revision adapter check receipt", path)
            for key in ("provider", "adapter", "check"):
                description(use[key], path + "." + key)
            check(
                use["provider"] not in seen
                and type(use["revision"]) is str
                and DIGEST.fullmatch(use["revision"])
                and use["receipt"] in receipts.values(),
                path,
                "unbound or repeated use",
                "Pin the provider ID and revision once and supply the receiving receipt digest.",
            )
            seen.add(use["provider"])
    check(
        covered == names,
        "needs",
        "unattached requirements",
        "Add each need to a route.",
    )
    result = dict(
        schema=SCHEMA,
        statement_version=version,
        evidence=plan["evidence"],
        terms=terms,
        needs=needs,
        routes=routes,
    )
    if "captures" in plan:
        selected = array(plan, "captures", "plan")
        seen = set()
        for i, row in enumerate(selected):
            site = f"captures[{i}]"
            fields(row, "module name source receipt", site)
            check(
                all(type(x) is str and x.strip() for x in row.values())
                and row["name"] not in seen
                and sum(p.endswith(".lean") and h == row["source"] for p, h in sources.items()) == 1
                and sum(
                    p.endswith(".atlas-lean.jsonl") and h == row["receipt"] for p, h in receipts.items()
                )
                == 1,
                site,
                "duplicate name or missing file pin",
                "Use one environment per entry and pin the exact Lean source and capture receipt.",
            )
            seen.add(row["name"])
        result["captures"] = selected
    return result


def binding(entry, path):
    data, h = read(path)
    plan = {k: v for k, v in data.items() if k not in ("statement_version", "schema")}
    check(
        str(path).endswith(".atlas.json") and packet(entry, plan) == data,
        path,
        "statement or packet changed",
        "Rebuild a *.atlas.json packet from the reviewed plan and unchanged entry.",
    )
    return data, {"path": str(path.absolute()), "sha256": h}


def attach(entry, path):
    _, pin = binding(entry, path)
    check(
        not any(p.endswith(".atlas.json") for p in pins(entry, "sources"))
        and pin["path"] not in pins(entry, "receipts"),
        path,
        "already attached",
        "Start with the original entry before attaching a single packet.",
    )
    return {**entry, "sources": [*entry["sources"], pin]}


def ordered(data):
    # Route order and the order of conjuncts have no logical significance.
    result = {k: data[k] for k in ("schema", "statement_version", "evidence")}
    result["terms"] = sorted(data["terms"])
    result["needs"] = sorted(data["needs"], key=canonical)
    result["captures"] = sorted(data.get("captures", []), key=canonical)
    result["routes"] = sorted(
        (
            {**r, "needs": sorted(r["needs"]), "uses": sorted(r["uses"], key=canonical)}
            for r in data["routes"]
        ),
        key=canonical,
    )
    return result


def verify(entry, path, result, report):
    data, pin = binding(entry, path)
    expected = digest(entry)
    repair = "Reconcile the exact entry, run the Atlas refresh and check, then read the same ID again."
    check(pin in entry["sources"], path, "packet pin mismatch", repair)
    for observed, action in ((result, "show"), (report, "check")):
        check(
            observed.get("schema") == SCHEMA
            and observed.get("action") == action
            and observed.get("grants_reuse") is False,
            action,
            "unexpected response or reuse flag",
            repair,
        )
        for field in ("generation", "snapshot"):
            key = observed.get(field)
            check(
                type(key) is str and DIGEST.fullmatch(key) and result.get(field) == key,
                action + "." + field,
                "inconsistent snapshot",
                repair,
            )
    counts = report.get("integrity")
    check(
        type(counts) is dict
        and all(type(counts.get(k)) is int for k in ("node", "subject", "search"))
        and counts["node"] > 0
        and counts["node"] == counts.get("subject") == counts.get("search")
        and type(report.get("database_sha256")) is str
        and DIGEST.fullmatch(report["database_sha256"]),
        "check.integrity",
        "missing integrity check or incomplete coverage",
        repair,
    )
    check(
        result.get("revision") == expected
        and result.get("name") == entry["name"]
        and result.get("status") == entry["status"]
        and result.get("active") is True
        and result.get("requires_recheck") is False
        and result.get("kind") == "Contribution"
        and result.get("file_check") == "direct citations match",
        "show",
        "entry mismatch or outstanding hold",
        repair,
    )
    for field, role in (("sources", "source"), ("receipts", "receipt")):
        selected = [s for s in result["sources"] if s["role"] == role]
        expected_pins = pins(entry, field)
        check(
            len(selected) == len(expected_pins)
            and {s["path"]: s["sha256"] for s in selected if s["pin"] == "match"} == expected_pins,
            "show." + field,
            "missing or changed citations",
            repair,
        )
    check(
        type(result.get("projection")) is dict
        and set(result["projection"]) | {"captures"} == set(data) | {"captures"}
        and all(type(result["projection"].get(k, [])) is list for k in ("needs", "routes", "terms", "captures"))
        and canonical(ordered(result["projection"])) == canonical(ordered(data)),
        "show.projection",
        "reported terms, requirements, uses or declarations differ",
        repair,
    )
    return dict(
        entry=expected,
        snapshot=report["snapshot"],
        generation=report["generation"],
        statement_version=data["statement_version"],
        outcome="reported metadata matches",
        grants_reuse=False,
        limit="Checks supplied local responses only. It cannot authenticate a verifier or prove a claim.",
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = cli.add_subparsers(dest="action", required=True)
    for action, extras in (
        ("packet", ["plan"]),
        ("attach", ["packet"]),
        ("verify", ["packet", "show", "check"]),
    ):
        cmd = sub.add_parser(action, allow_abbrev=False)
        for field in ["entry", *extras]:
            cmd.add_argument(field, type=Path)
    args = cli.parse_args()
    entry = read(args.entry, 128 * 1024)[0]
    if args.action == "packet":
        result = packet(entry, read(args.plan)[0])
    elif args.action == "attach":
        result = attach(entry, args.packet)
    else:
        result = verify(
            entry,
            args.packet,
            read(args.show, 8 * 1024 * 1024)[0],
            read(args.check, 8 * 1024 * 1024)[0],
        )
    print(canonical(result).decode())


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        sys.exit(
            f"NYE-RESEARCH-01 | {exc} | Inspect the named input and rerun research.py before filing or handoff."
        )
