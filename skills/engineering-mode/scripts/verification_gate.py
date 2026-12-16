"""Plan and judge repository-owned verification obligations without running candidate code."""

import fnmatch
import hashlib
import json
import os
from pathlib import Path
from runpy import run_path
import re
import subprocess
import sys
import threading


POLICY = ".nyestack/guarantees.json"
STAGES = ("merge", "deploy", "release", "rollout")
LIMIT = 1 << 20
ID = re.compile(r"[a-z][a-z0-9._-]{0,95}\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


def require(condition, field, remedy):
    if not condition:
        raise ValueError(f"{field}: {remedy}")


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, name, "remove the duplicate JSON field and rerun")
        result[name] = value
    return result


def load(data, source):
    require(len(data) <= LIMIT, source, "reduce this JSON input to at most 1 MiB")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ValueError(f"{source}: invalid JSON ({exc})") from exc


def read_json(path):
    require(Path(path).is_file(), path, "provide a regular JSON file from the trusted controller")
    with Path(path).open("rb") as stream:
        return load(stream.read(LIMIT + 1), path)


def fields(obj, names, where):
    require(isinstance(obj, dict) and set(obj) == set(names), where,
            f"supply exactly the fields {', '.join(sorted(names))}")


def check_id(value, where):
    require(isinstance(value, str) and ID.fullmatch(value), where, "use a lowercase check or guide identifier")


def check_digest(value, where):
    require(isinstance(value, str) and DIGEST.fullmatch(value), where, "supply a lowercase SHA-256 digest")


def array(value, where, bound):
    require(isinstance(value, list) and 0 < len(value) <= bound, where,
            f"supply between 1 and {bound} entries")


def validate_policy(policy):
    fields(policy, ("version", "guarantees"), POLICY)
    require(type(policy["version"]) is int and policy["version"] == 1, POLICY, "use schema version 1")
    array(policy["guarantees"], "guarantees", 512)
    by_id = {}
    for row in policy["guarantees"]:
        fields(row, ("id", "paths", "skills", "stages"), "guarantees[]")
        key = row["id"]
        check_id(key, "guarantee.id")
        require(key not in by_id, key, "give each guarantee a unique identifier")
        for name in ("paths", "skills"):
            values = row[name]
            array(values, f"{key}.{name}", 128)
            require(all(isinstance(v, str) for v in values) and len(set(values)) == len(values),
                    f"{key}.{name}", "use distinct strings")
        for pattern in row["paths"]:
            require(0 < len(pattern) <= 512 and not set(pattern.split("/")) & {"", ".", ".."}
                    and all(c.isprintable() for c in pattern), f"{key}.paths",
                    "declare a repository-relative file pattern without empty or parent components")
        for skill in row["skills"]:
            check_id(skill, f"{key}.skills")
        stages = row["stages"]
        require(isinstance(stages, dict) and bool(stages) and set(stages) <= set(STAGES),
                f"{key}.stages", f"declare supported stages from {', '.join(STAGES)}")
        for stage, checks in stages.items():
            where = f"{key}.{stage}"
            array(checks, where, 128)
            seen = set()
            for check in checks:
                fields(check, ("id", "issuer"), where)
                check_id(check["id"], where)
                check_id(check["issuer"], where)
                require(check["id"] not in seen, where, "give each check a unique id within its guarantee and stage")
                seen.add(check["id"])
        by_id[key] = row
    return by_id


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical_sha(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii"))


def git(repo, *args, limit=LIMIT):
    with subprocess.Popen(["git", "--no-replace-objects", "-C", str(repo), *args],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"}) as child:
        timer = threading.Timer(60, child.kill)
        timer.start()
        try:
            data = child.stdout.read(limit + 1)
            require(len(data) <= limit, f"git {args[0]}", f"input exceeds {limit} bytes; review scope before proceeding")
            require(child.wait(timeout=60) == 0, f"git {args[0]}",
                    "fetch the exact objects and verify the trusted clone, timeout and repository inputs")
            return data
        finally:
            timer.cancel()
            if child.poll() is None:
                child.kill()
            child.stdout.close()


def subject(repo, base, head, candidate):
    for name, oid in (("base", base), ("head", head), ("candidate", candidate)):
        require(isinstance(oid, str) and COMMIT.fullmatch(oid), name, "supply a full lowercase Git commit ID")
        require(git(repo, "cat-file", "-t", oid).strip() == b"commit", name, "use a commit object")
    tree, parents = git(repo, "show", "--no-patch", "--no-show-signature", "--format=%T%n%P", candidate).decode().splitlines()
    parent_ids = parents.split()
    require((candidate == head and parent_ids == [base]) or (head != base and parent_ids == [base, head]),
            "candidate.parents", "supply a two-parent combined commit in base/head order, or its direct single-parent fast-forward")
    return {"base": base, "head": head, "candidate": candidate, "tree": tree}


def composition():
    script = Path(__file__).resolve().parents[2] / "compose-guarantees/scripts/composition.py"
    require(script.is_file(), script, "install compose-guarantees beside engineering-mode to verify enrolled contracts")
    return run_path(str(script))


def build_plan(repo, base, head, candidate, stage, context, required):
    require(stage in STAGES, "stage", f"select one of {', '.join(STAGES)}")
    keys = {"target", "generation", "config_sha256"}
    if stage != "merge":
        keys.add("artifact_sha256")
    if isinstance(context, dict) and "successor_sha256" in context:
        keys.add("successor_sha256")
        check_digest(context["successor_sha256"], "context.successor_sha256")
    if isinstance(context, dict):
        keys.update(context.keys() & {"runs", "dependencies", "handoff"})
        if "handoff" in context:
            link = context["handoff"]
            fields(link, ("authority_sha256", "operation"), "context.handoff")
            check_digest(link["authority_sha256"], "context.handoff.authority_sha256")
            check_id(link["operation"], "context.handoff.operation")
            require(stage != "deploy", "context.handoff", "use merge, release or rollout for reviewed work")
    fields(context, keys, "context")
    require(isinstance(context["target"], str) and 0 < len(context["target"]) <= 512 and
            all(c.isprintable() for c in context["target"]) and context["target"].strip(), "context.target",
            "supply the protected repository and action target")
    require(type(context["generation"]) is int and 0 < context["generation"] <= 2**63-1, "context.generation",
            "use the current positive assignment generation from the controller")
    for key in keys & {"config_sha256", "artifact_sha256"}:
        check_digest(context[key], f"context.{key}")
    identity = subject(repo, base, head, candidate)
    entry = git(repo, "ls-tree", "--full-tree", "-z", base, "--", POLICY)
    match = re.fullmatch(rb"100(?:644|755) blob ([0-9a-f]{40}|[0-9a-f]{64})\t"
                         + re.escape(POLICY.encode()) + rb"\0", entry)
    require(match, POLICY, "enroll a regular tracked manifest in the trusted base; symlinks cannot declare obligations")
    raw = git(repo, "cat-file", "blob", match.group(1).decode("ascii"))
    registry = validate_policy(load(raw, POLICY))
    required = set(required)
    for item in required:
        require(item in registry and stage in registry[item]["stages"], "--require-guarantee",
                f"register {item!r} with obligations at stage {stage!r} before requiring it")
    diff = git(repo, "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--no-relative", "--name-only",
               "-z", base, candidate, "--", limit=8 * LIMIT)
    paths = sorted(os.fsdecode(p) for p in diff.split(b"\0") if p)
    entries = [(key, row) for key, row in sorted(registry.items()) if stage in row["stages"]]
    require(len(paths) * sum(len(row["paths"]) for _, row in entries) <= 4_000_000, "plan.scope",
            "split this candidate or arrange separate verified coverage; the glob comparison budget is exhausted")
    selected, obligations, skills = [], [], set()
    dependencies, contracted, seeds = set(), None, {}
    match_bytes = 0
    for key, row in entries:
        matches = sorted(p for p in paths if any(fnmatch.fnmatchcase(p, pattern) for pattern in row["paths"]))
        if matches or key in required:
            seeds[key] = matches
            match_bytes += sum(len(os.fsencode(name)) + 1 for name in matches)
            require(match_bytes <= 8 * LIMIT, "plan.paths",
                    "split the candidate or narrow overlapping patterns; the matched path output exceeds 8 MiB")
    if git(repo, "ls-tree", "--full-tree", "-z", base, "--", ".nyestack/contracts.json"):
        contracted, dependencies = composition()["extend"](globals(), repo, identity, registry, paths, stage, seeds, context)
        if dependencies:
            skills.add("compose-guarantees")
    if "dependencies" in context:
        require(contracted and "dependency_inputs_sha256" in contracted, "context.dependencies",
                "enable dependency discovery at this stage in the trusted registry")
    if "runs" in context:
        require(contracted and "observers" in contracted, "context.runs", "enroll independent observers in the base")
    for key, row in entries:
        if key in seeds or key in dependencies:
            selected.append({"guarantee": key, "changed_paths": seeds.get(key, []), "assigned": key in required})
            skills.update(row["skills"])
            for check in sorted(row["stages"][stage], key=lambda c: c["id"]):
                obligations.append({"guarantee": key, "check": check["id"], "issuer": check["issuer"]})
    require(len(obligations) <= 4096, "plan.obligations", "split the assignment to at most 4096 required results")
    body = {"version": 1, "subject": identity, "context": context, "stage": stage,
            "policy_sha256": sha(raw), "verifier_sha256": sha(Path(__file__).read_bytes()),
            "arguments_sha256": sha(Path(__file__).with_name("gate_arguments.py").read_bytes()),
            "selected": selected, "skills": sorted(skills), "obligations": obligations}
    if "handoff" in context:
        body["controller_sha256"] = {name: sha(Path(__file__).with_name(name).read_bytes()) for name in (
            "worker_delivery.py", "session_store.py", "session.py", "skill_gate.py", "route.py", "registry.py")}
    if contracted is not None:
        body["composition"] = contracted
    return {**body, "plan_sha256": canonical_sha(body)}


def decide(plan, receipts, evidence=(), attestations=(), *, session=None, token=None, recompute=None):
    receipts = list(receipts)
    origins = {}
    if "observers" in plan.get("composition", {}):
        require(not receipts and next(iter(evidence), None) is None, "observers",
                "signed policy requires --attestation instead of raw receipts or evidence")
        receipts, evidence, origins = composition()["ATTEST"]["authenticate"](globals(), plan, attestations)
    else:
        require(next(iter(attestations), None) is None, "attestations", "first enroll observers in the trusted base")
    expected = {(r["guarantee"], r["check"]): r["issuer"] for r in plan["obligations"]}
    seen, problems = set(), []
    for i, row in enumerate(receipts):
        where = f"receipt[{i}]"
        fields(row, ("version", "plan_sha256", "guarantee", "check", "issuer", "status", "evidence_sha256"), where)
        require(type(row["version"]) is int and row["version"] == 1, where, "use receipt version 1")
        for field in ("guarantee", "check", "issuer"):
            check_id(row[field], f"{where}.{field}")
        for field in ("evidence_sha256", "plan_sha256"):
            check_digest(row[field], f"{where}.{field}")
        require(row["status"] in ("pass", "fail", "unknown"), where, "report pass, fail or unknown")
        key = row["guarantee"], row["check"]
        label = "/".join(key)
        if key in seen or expected.get(key) != row["issuer"]:
            problems.append(f"{label}: unexpected or duplicate receipt or wrong issuer; retrieve one authorized observation")
        if row["plan_sha256"] != plan["plan_sha256"]:
            problems.append(f"{label}: stale or different plan; rerun against this exact subject and configuration")
        if row["status"] != "pass":
            problems.append(f"{label}: {row['status']}; inspect the observation, resolve the failure or uncertainty and recheck")
        seen.add(key)
    for key in sorted(expected.keys() - seen):
        problems.append(f"{'/'.join(key)}: missing receipt; run the assigned verifier and retrieve its result")
    reports = {}
    if "composition" in plan and not problems:
        failures, reports = composition()["inspect"](globals(), plan, receipts, evidence)
        problems.extend(failures)
    elif "composition" not in plan and next(iter(evidence), None) is not None:
        problems.append("Unexpected typed evidence. Enroll a contract registry before relying on these checks.")
    verdict = "hold" if problems else "pass" if expected else "not-applicable"
    result = {"verdict": verdict, "plan_sha256": plan["plan_sha256"], "problems": problems,
            **({"authenticated": origins} if origins else {}),
            **({"observations": reports} if reports else {})}
    if "handoff" in plan.get("context", {}):
        if verdict == "pass":
            if not session or not token or not recompute:
                result["verdict"] = "hold"
                problems.append("Missing controller review. Supply --session and --expect-session for the protected plan.")
            else:
                publish = run_path(str(Path(__file__).with_name("session.py")))["publication"]
                used = canonical_sha({"receipts": receipts, "result": result})
                result["publication"] = publish(session, token, plan, used, recompute)
    else:
        require(session is None and token is None, "handoff", "bind the protected context.handoff before using a session")
    return result


def observations(paths):
    total = 0
    for name in paths:
        path = Path(name)
        require(path.is_file(), path, "supply a regular evidence file")
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
        total += len(data)
        require(total <= 16 * LIMIT, "evidence", "split this assignment. Observation files exceed 16 MiB")
        yield data


def main(argv=None):
    parser_type = run_path(str(Path(__file__).resolve().with_name("gate_arguments.py")))["GateParser"]
    parser = parser_type(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for command in ("plan", "verify"):
        args = commands.add_parser(command)
        args.add_argument("--repo", type=Path, default=Path("."))
        for field in ("base", "head", "candidate", "context"):
            args.add_argument(f"--{field}", required=True)
        args.add_argument("--stage", choices=STAGES, required=True)
        args.add_argument("--require-guarantee", action="append", default=[])
        if command == "verify":
            args.add_argument("--session", type=Path, help="controller-owned decision log for a bound handoff")
            args.add_argument("--expect-session", help="current controller token, required for a bound handoff")
            args.add_argument("--attestation", action="append", default=[])
            args.add_argument("--evidence", action="append", default=[])
            args.add_argument("--receipt", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        def recompute():
            return build_plan(args.repo, args.base, args.head, args.candidate, args.stage,
                              read_json(args.context), args.require_guarantee)

        plan = recompute()
        if args.action == "plan":
            print(json.dumps(plan, indent=2, sort_keys=True))
            return 0
        require(len(args.receipt) <= 4096, "--receipt", "split this assignment; at most 4096 receipts are accepted")
        require(len(args.evidence) <= 4096, "--evidence", "split this assignment. Supply at most 4096 observations")
        require(len(args.attestation) <= 256, "--attestation", "split the signed assignment")
        result = decide(plan, (read_json(name) for name in args.receipt), observations(args.evidence),
                        observations(args.attestation), session=args.session, token=args.expect_session,
                        recompute=recompute)
        print(json.dumps(result, indent=2, sort_keys=True))
        return {"pass": 0, "hold": 1, "not-applicable": 3}[result["verdict"]]
    except (ValueError, OSError, RecursionError, subprocess.TimeoutExpired) as exc:
        print(f"NYE-VERIFY-001: {exc}. Fix the named input and rerun {args.action} with trusted inputs.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
