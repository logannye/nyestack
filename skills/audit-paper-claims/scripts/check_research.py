"""Check a small, local research record against independently reviewed claim fingerprints."""

import argparse
from collections import defaultdict
from fractions import Fraction
from graphlib import CycleError, TopologicalSorter
import hashlib
import json
from pathlib import Path
import re
import sys


def require(condition, where, repair):
    if not condition:
        raise ValueError(f"{where}: {repair}")


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, key, "duplicate JSON key hides an observation. Keep one authoritative entry.")
        obj[key] = value
    return obj


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: invalid record. Correct the JSON. {exc}") from exc


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def fields(obj, expected, where):
    require(isinstance(obj, dict), where, "supply an object with named fields.")
    delta = sorted(set(obj) ^ set(expected))
    require(not delta, where, f"missing or unexpected keys {delta}. Reconcile against the declared schema or roster.")


def identifier(value, where):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value),
            where, "use a stable ASCII identifier starting with a letter or digit.")


def ids(items, where):
    require(isinstance(items, list), where, "supply an array of IDs.")
    for i, item in enumerate(items):
        identifier(item, f"{where}[{i}]")
    require(len(set(items)) == len(items), where, "remove duplicate IDs after reconciling their origin.")


def file_path(root, name, where):
    identifier(name, where)
    path = root / name
    require(not path.is_symlink() and path.is_file(), where,
            f"restore {name} as a local regular file beside the study. Links are unsupported.")
    return path


def validate(study):
    fields(study, ["version", "artifacts", "comparisons", "claims"], "study")
    require(type(study["version"]) is int and study["version"] == 1, "version", "use study version 1.")
    known = set()
    for key in ("artifacts", "comparisons", "claims"):
        require(isinstance(study[key], dict), key, "supply an object keyed by unique IDs.")
        for name in study[key]:
            identifier(name, key)
            require(name not in known, name, "IDs must be distinct across claims and evidence.")
            known.add(name)
    for name, filename in study["artifacts"].items():
        identifier(filename, name)
    for name, spec in study["comparisons"].items():
        fields(spec, ["protocol", "baseline", "candidate", "cases", "weight", "max_attempts", "record"], name)
        for key in ("protocol", "baseline", "candidate", "record"):
            identifier(spec[key], f"{name}.{key}")
        require(spec["baseline"] != spec["candidate"], name, "use two distinct immutable arm IDs.")
        require(type(spec["max_attempts"]) is int and spec["max_attempts"] >= 2, name,
                "budget at least two attempts in total, one for each arm.")
        require(spec["weight"] in ("case", "group"), name, "freeze weight as case or group.")
        require(isinstance(spec["cases"], dict) and spec["cases"], name, "freeze a nonempty case roster.")
        for case, unit in spec["cases"].items():
            identifier(case, name)
            fields(unit, ["group", "source"], f"{name}.{case}")
            for key in unit:
                identifier(unit[key], f"{name}.{case}.{key}")
    claims = study["claims"]
    require(claims, "claims", "include at least one claim. An empty audit cannot clear review.")
    graph = {}
    used = set()
    for name, claim in claims.items():
        fields(claim, ["text", "uses"], name)
        require(isinstance(claim["text"], str) and claim["text"].strip(), name, "state the exact claim.")
        ids(claim["uses"], f"{name}.uses")
        refs = set(claim["uses"])
        require(refs and refs <= known, name, f"attach evidence and resolve missing IDs {sorted(refs-known)}.")
        graph[name] = refs.intersection(claims)
        used.update(refs)
    unused = sorted(known - set(claims) - used)
    require(not unused, "study", f"unreferenced evidence {unused}. Bind it to a claim or move it out of scope.")
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError(f"claims: circular support {exc.args[1]}. Supply independent evidence.") from exc


def compare(spec, record, plan, where):
    fields(record, ["plan_sha256", "exposure", "attempts"], where)
    require(record["plan_sha256"] == plan, where,
            "record belongs to another plan. Recover its frozen study or rerun under this plan.")
    exposure = record["exposure"]
    fields(exposure, ["coverage", "seen_sources"], where + ".exposure")
    require(exposure["coverage"] == "complete", where, "exposure history incomplete. Establish coverage first.")
    ids(exposure["seen_sources"], where + ".seen_sources")
    cases = spec["cases"]
    overlap = set(exposure["seen_sources"]) & {unit["source"] for unit in cases.values()}
    require(not overlap, where, f"source overlap {sorted(overlap)}. Reserve fresh confirmation evidence.")
    attempts = record["attempts"]
    require(isinstance(attempts, list), where, "supply the ordered attempt history.")
    require(len(attempts) <= spec["max_attempts"], where, "attempt budget exceeded. Retain all attempts and reopen review.")
    arms = (spec["baseline"], spec["candidate"])
    next_number = dict.fromkeys(arms, 1)
    results = {}
    for i, event in enumerate(attempts):
        loc = f"{where}.attempts[{i}]"
        fields(event, ["arm", "number", "outcome"], loc)
        arm, number, outcome = event["arm"], event["number"], event["outcome"]
        require(arm in arms, loc, "unexpected arm. Match the frozen assignment.")
        require(arm not in results, loc, "attempt after completion. Do not select among completed reruns.")
        require(type(number) is int and number == next_number[arm], loc,
                f"expected attempt {next_number[arm]} for {arm}. Reconcile retries with the controller.")
        next_number[arm] += 1
        if outcome == "interrupted":
            continue
        require(isinstance(outcome, dict), loc, "unresolved outcome. Only a documented interruption permits retry.")
        fields(outcome, cases, loc)
        for case, value in outcome.items():
            require(type(value) is int and value in (0, 1), f"{loc}.{case}", "recover binary score 0 or 1.")
        results[arm] = outcome
    require(len(results) == 2, where, f"incomplete arms {sorted(set(arms)-results.keys())}. Recover missing evidence.")
    totals = defaultdict(int)
    counts = defaultdict(int)
    for case, unit in cases.items():
        group = unit["group"]
        totals[group] += results[arms[1]][case] - results[arms[0]][case]
        counts[group] += 1
    pooled = Fraction(sum(totals.values()), len(cases))
    balanced = sum(Fraction(totals[g], counts[g]) for g in totals) / len(totals)
    primary = pooled if spec["weight"] == "case" else balanced
    return {"cases": len(cases), "groups": len(totals), "attempts": len(attempts),
            "case": str(pooled), "group": str(balanced), "difference": str(primary)}


def audit(root, study, order, plans, review):
    claims = study["claims"]
    pins, expected = {}, {}
    if review is not None:
        fields(review, ["claims", "differences"], "review")
        pins, expected = review["claims"], review["differences"]
        require(isinstance(pins, dict) and pins, "review.claims", "supply independently reviewed claim fingerprints.")
        require(isinstance(expected, dict), "review.differences", "supply the independently derived primary effects.")
        for name, pin in pins.items():
            identifier(name, "review.claims")
            require(isinstance(pin, str) and re.fullmatch("[0-9a-f]{64}", pin), name, "recover the reviewed SHA-256.")
        for name, value in expected.items():
            identifier(name, "review.differences")
            require(isinstance(value, str), name, "use a reduced fraction or integer string.")
    errors, hashes, effects, report = {}, {}, {}, {}
    for name, filename in study["artifacts"].items():
        try:
            data = file_path(root, filename, name).read_bytes()
            require(data, name, f"{filename} is empty. Restore the evidence.")
            hashes[name] = digest(["artifact", filename, hashlib.sha256(data).hexdigest()])
        except (ValueError, OSError) as exc:
            errors[name] = str(exc)
    for name, spec in study["comparisons"].items():
        try:
            record = load(file_path(root, spec["record"], name))
            result = compare(spec, record, plans[name], name)
            effects[name] = result
            require(review is None or expected.get(name) == result["difference"], name,
                    f"primary effect {result['difference']} differs from review or is unreviewed. Check units and weights.")
            hashes[name] = digest(["comparison", record, result])
        except (ValueError, OSError) as exc:
            errors[name] = str(exc)
    for name in order:
        claim = claims[name]
        blocked = sorted(key for key in claim["uses"] if key in errors)
        if blocked:
            errors[name] = f"recheck after resolving {blocked}"
            report[name] = {"status": "blocked", "by": blocked}
            continue
        support = {key: hashes[key] for key in claim["uses"]}
        fingerprint = digest(["claim-v1", name, claim["text"], support])
        hashes[name] = fingerprint
        status = "unreviewed" if review is None else "current"
        if review is not None and pins.get(name) != fingerprint:
            errors[name] = "claim or support changed or lacks review. Reassess the statement and its evidence."
            status = "reopen"
        report[name] = {"status": status, "sha256": fingerprint}
    removed = sorted((pins.keys() - claims.keys()) | (expected.keys() - study["comparisons"].keys()))
    if removed:
        errors["/review"] = f"reviewed IDs removed {removed}. Account for withdrawals explicitly."
    status = "hold" if errors else ("unreviewed" if review is None else "current")
    return {"status": status, "claims": report, "comparisons": effects, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for verb in ("plan", "inspect", "check"):
        command = commands.add_parser(verb)
        command.add_argument("study", type=Path)
        if verb == "check":
            command.add_argument("review", type=Path)
    args = parser.parse_args()
    try:
        study = load(args.study)
        order = validate(study)
        plans = {key: digest(["paired-binary-v1", key, spec]) for key, spec in study["comparisons"].items()}
        result = {"status": "planned", "plan_sha256": plans}
        if args.command != "plan":
            review = load(args.review) if args.command == "check" else None
            require(args.command != "check" or isinstance(review, dict), "review", "supply a reviewed object.")
            result = audit(args.study.parent, study, order, plans, review)
    except (ValueError, OSError, RecursionError) as exc:
        print(f"{args.study}: {exc} Correct the input and rerun {args.command}.", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(result["status"] == "hold")


if __name__ == "__main__":
    sys.exit(main())
