"""Compare two trusted local Atlas v1 catalogs. Output is private discovery metadata."""

import argparse
from collections import Counter, defaultdict, deque
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(data.encode()).hexdigest()


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def check(condition, location):
    if not condition:
        raise ValueError(location)


def load(path):
    read = gzip.open if path.suffix == ".gz" else open
    with read(path, "rt", encoding="utf-8") as stream:
        doc = json.load(stream, object_pairs_hook=unique)
    check(isinstance(doc, dict) and type(doc.get("version")) is int and doc["version"] == 1,
          "expected Atlas catalog version 1")
    body = {k: v for k, v in doc.items() if k not in ("snapshot", "date")}
    check(digest(body) == doc["snapshot"], "snapshot digest mismatch")
    if re.fullmatch(r"[a-f0-9]{64}\.json\.gz", path.name):
        check(path.name.split(".")[0] == doc["snapshot"], "wrong history snapshot")
    check(doc["issues"] == [], "catalog reports unresolved issues")
    items, groups, pins = doc["items"], doc["groups"], doc["pins"]
    check(isinstance(items, list) and isinstance(groups, dict) and isinstance(pins, dict),
          "invalid items, groups or pins")
    for pin in pins.values():
        check(isinstance(pin, str) and re.fullmatch("[0-9a-f]{64}", pin), "invalid source pin")
    context = {}
    for key, group in groups.items():
        check(isinstance(group, dict), "invalid group")
        refs = [group[k] for k in ("table", "register", "evidence", "audit", "toolchain_source") if k in group]
        context[key] = digest([group, [pins[r] for r in refs]])

    records = {}
    entries = {}
    for number, item in enumerate(items):
        at = f"items[{number}]"
        check(isinstance(item, dict) and all(isinstance(item.get(k), str) and item[k].strip()
              for k in ("id", "kind", "src", "group")), f"{at} missing identity or provenance")
        key = item["id"]
        check(key not in records, f"{at}.id duplicate")
        check(type(item.get("archived", False)) is bool, f"{at}.archived invalid")
        refs = item.get("links", [])
        check(isinstance(refs, list) and all(type(i) is int and 0 <= i < len(items) for i in refs),
              f"{at}.links invalid index")
        # An insertion can move every target without changing a single relationship.
        links = [items[i]["id"] for i in refs]
        fingerprint = digest([dict(item, links=links), pins[item["src"]], context[item["group"]]])
        row = {"id": key, "kind": item["kind"], "group": item["group"], "revision": fingerprint,
               "review": "inspect"}
        if item["kind"] == "Contribution":
            fields = item["fields"]
            check(isinstance(fields, dict) and isinstance(fields.get("status"), str), f"{at}.fields.status")
            entry = item["entry"]
            check(entry == fields["id"] == pins[item["src"]] and entry not in entries, f"{at}.entry identity")
            entries[entry] = fields
            row.update(status=fields["status"], supersedes=fields["supersedes"])
            if fields["status"] != "locally-checked" or fields.get("integrity") != "Pinned files match":
                row["review"] = "hold"
        if item.get("archived"):
            row["review"] = "hold"
            row["archived"] = True
        records[key] = (row, links)
    # The Atlas keys immutable contribution versions by digest, not by display name.
    replaced = set()
    families = set()
    for entry, fields in entries.items():
        family = (fields["project"], fields["name"])
        prior = fields["supersedes"]
        check(isinstance(prior, str), "invalid supersedes field")
        if prior:
            check(prior in entries and prior not in replaced and prior != entry,
                  "missing or conflicting contribution predecessor")
            check((entries[prior]["project"], entries[prior]["name"]) == family,
                  "supersedes crosses contribution families")
            replaced.add(prior)
        families.add(family)
    heads = set()
    visited = set()
    for entry, fields in entries.items():
        check((entry in replaced) == (fields["status"] == "superseded"), "inconsistent superseded status")
        if entry not in replaced:
            family = (fields["project"], fields["name"])
            check(family not in heads, "conflicting current contributions")
            heads.add(family)
            while entry:
                check(entry not in visited, "cyclic contribution history")
                visited.add(entry)
                entry = entries[entry]["supersedes"]
    check(heads == families and visited == entries.keys(), "incomplete contribution history")
    return doc, records


def compare(current, previous):
    doc, now = current
    base, old = previous or ({}, {})
    changed = {}
    reverse = defaultdict(set)
    for records in (old, now):
        for key, (_, links) in records.items():
            for link in links:
                reverse[link].add(key)
    for key in now.keys() | old.keys():
        if key not in now:
            changed[key] = "removed"
        elif key not in old:
            changed[key] = "added" if previous else "inventory"
        elif now[key][0]["revision"] != old[key][0]["revision"]:
            changed[key] = "changed"

    # A recorded citation can reopen a review. It cannot establish proof dependence.
    queue = deque(changed)
    while queue:
        for referrer in reverse[queue.popleft()]:
            if referrer not in changed:
                changed[referrer] = "linked"
                queue.append(referrer)
    rows = []
    for key, change in sorted(changed.items()):
        record = dict((now if key in now else old)[key][0], change=change)
        if key in old:
            record["previous_revision"] = old[key][0]["revision"]
        if change == "removed":
            record["review"] = "hold"
        rows.append(record)

    # Expose possible invalidations outside record-level references separately.
    def differences(field):
        left, right = base[field], doc[field]
        return sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))

    return {"version": 1, "scope": "private discovery only", "snapshot": doc["snapshot"],
            "baseline": base.get("snapshot"), "previous_count": len(old) if previous else None,
            "current_count": len(now), "unchanged_count": len(now.keys() - changed.keys()),
            "changes": dict(Counter(changed.values())),
            "changed_pins": differences("pins") if previous else [],
            "changed_groups": differences("groups") if previous else [],
            "roots_changed": bool(previous and base.get("roots") != doc.get("roots")),
            "records": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--since", type=Path, help="previous reviewed catalog.json or history snapshot .json.gz")
    args = parser.parse_args()
    catalogs = []
    for path in (args.catalog, args.since):
        if path is None:
            continue
        try:
            catalogs.append(load(path))
        except (ValueError, KeyError, TypeError, OSError, EOFError, RecursionError) as exc:
            parser.error(f"{path}: ATLAS001 {exc}. Coverage unknown. Check the exact v1 snapshot with "
                         "atlas.py check, restore the verified input and rerun scan.py.")
    result = compare(catalogs[0], catalogs[1] if args.since else None)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
