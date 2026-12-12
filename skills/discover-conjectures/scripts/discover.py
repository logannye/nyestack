"""Find minimal positive conjunctions implying a Boolean target on a finite table."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys


LIMIT = 2 * 1024 * 1024


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {ascii(key)[:70]}. Supply one value per key")
        result[key] = value
    return result


def read(path):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError(f"file exceeds {LIMIT} bytes. Supply a bounded study")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique), hashlib.sha256(raw).hexdigest()


def fields(value, keys, location):
    if type(value) is not dict or value.keys() != set(keys):
        raise ValueError(f"{location} has an incomplete or unexpected schema. Supply exactly {sorted(keys)}")


def check_id(value, location):
    if type(value) is not str or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", value):
        raise ValueError(f"{location} requires an ID of 1 to 64 ASCII letters, digits, underscores or hyphens")


def integer(value, limit, name):
    if type(value) is not int or not 1 <= value <= limit:
        raise ValueError(f"{name} must be an integer from 1 to {limit}")


def table(rows, columns):
    if type(rows) is not dict or not 1 <= len(rows) <= 1024:
        raise ValueError("rows requires an object with 1 to 1024 distinct cases")
    ids = sorted(rows)
    masks = dict.fromkeys(columns, 0)
    for i, key in enumerate(ids):
        check_id(key, f"rows key {i + 1}")
        fields(rows[key], columns, f"rows.{key}")
        for col, flag in rows[key].items():
            if type(flag) is not bool:
                raise ValueError(f"rows.{key}.{col} must be true or false. Resolve missing observations first")
            if flag:
                masks[col] |= 1 << i
    return ids, masks


def covered(data, terms):
    ids, masks = data
    hits = (1 << len(ids)) - 1
    for name in terms:
        hits &= masks[name]
    return hits


def first(ids, mask):
    return ids[(mask & -mask).bit_length() - 1] if mask else None


def mine(study, digest):
    fields(study, ["version", "target", "features", "max_terms", "min_support", "rows"], "development")
    integer(study["version"], 1, "version")
    features, target = study["features"], study["target"]
    check_id(target, "target")
    if type(features) is not list or not 1 <= len(features) <= 16:
        raise ValueError("features requires a list of 1 to 16 IDs")
    for i, key in enumerate(features):
        check_id(key, f"features[{i}]")
    if len(set(features + [target])) != len(features) + 1:
        raise ValueError("features and target must have distinct IDs")
    data = table(study["rows"], features + [target])
    ids, masks = data
    integer(study["max_terms"], min(4, len(features)), "max_terms")
    integer(study["min_support"], len(ids), "min_support")
    candidates = []
    considered = 0
    for size in range(study["max_terms"] + 1):
        for terms in itertools.combinations(sorted(features), size):
            considered += 1
            hits = covered(data, terms)
            if hits.bit_count() < study["min_support"] or hits & ~masks[target]:
                continue
            witnesses = {}
            for dropped in terms:
                weaker = covered(data, (t for t in terms if t != dropped))
                witnesses[dropped] = first(ids, weaker & ~masks[target])
            if all(witnesses.values()):
                candidates.append(dict(terms=list(terms), support=hits.bit_count(), deletion_witnesses=witnesses))
    return dict(development_sha256=digest, target=target, scope="finite rows only",
                considered=considered, candidates=candidates)


def challenge(report, study, probe, digest):
    fields(probe, ["development_sha256", "rows"], "challenge")
    if probe["development_sha256"] != report["development_sha256"]:
        raise ValueError("development_sha256 mismatch. Restore the original development bytes or start a new study")
    data = table(probe["rows"], study["features"] + [study["target"]])
    ids, masks = data
    overlap = study["rows"].keys() & probe["rows"].keys()
    if overlap:
        raise ValueError(f"rows.{min(overlap)} overlaps development. Supply separate challenge cases")
    report["challenge_sha256"] = digest
    for candidate in report["candidates"]:
        hits = covered(data, candidate["terms"])
        failures = hits & ~masks[study["target"]]
        status = "refuted" if failures else "unrefuted" if hits else "unexercised"
        candidate["challenge"] = dict(status=status, support=hits.bit_count(), failures=failures.bit_count(),
                                      counterexample=first(ids, failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    verbs = parser.add_subparsers(required=True)
    for name, help_text in (("mine", "Search development cases"),
                            ("challenge", "Replay the original search and test on separate cases")):
        sub = verbs.add_parser(name, help=help_text)
        sub.add_argument("development", type=Path)
        if name == "challenge":
            sub.add_argument("challenge", type=Path)
    args = parser.parse_args()
    path = args.development
    try:
        study, digest = read(path)
        report = mine(study, digest)
        if hasattr(args, "challenge"):
            path = args.challenge
            challenge(report, study, *read(path))
    except (OSError, ValueError, RecursionError) as error:
        print(f"{ascii(str(path))}: {error}. Check the input against references/search.md and rerun.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
