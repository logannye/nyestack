"""Preview or enforce adoption at a private, controller-owned local artifact registry."""

import base64
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OUTPUTS = run_path(str(HERE / "outputs.py"))
K, S = OUTPUTS["K"], OUTPUTS["S"]
INVENTORY = run_path(str(HERE / "project_inventory.py"))
E = run_path(str(HERE / "project_events.py"))
need, sha, digest, key, now = S["need"], S["sha"], S["digest"], S["key"], K["now"]
GUIDANCE = {
    "advisory": "inventory and missing prerequisites only",
    "shadow": "replay would permit or hold a local registration, without a write",
    "enforced": "only a committed publication and a fresh read can supply registered bytes",
}
ERRORS = (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError)


def report(log):
    slots = {}
    for name, slot in log.slots.items():
        state = {k: v for k, v in slot.items() if k != "plan"}
        plan = slot["plan"]
        state.update(generation=plan["generation"], candidate=plan["candidate"], priority=plan["priority"],
                     plan_sha256=S["identity"]("project-plan", plan))
        if slot["phase"] == "assigned" and now() >= slot["expires"]:
            state["phase"] = "expired"
        slots[name] = state
    affected = {}
    unavailable = K["State"](log).problems if any(x["version"] == 2 for x in log.publications.values()) else {}
    for operation, item in log.publications.items():
        if item["version"] == 2:
            slot = log.slots[item["destination"]]
            affected[operation] = {"destination": item["destination"], "applications": item["applications"],
                                   "open_support": {r: unavailable[r] for r in item["support"] if r in unavailable},
                                   "retired": slot["active"] != item["active"] or slot["phase"] == "retired",
                                   "historical_only": True}
    return {"applications": affected, "destinations": slots, "capacity": E["capacity"](log.slots, now()),
            "operations": sorted(log.publications), "authority": "history only. Use read to revalidate the result"}


def coverage(a, plan, log):
    need(plan["project"] == log.policy["project"] and plan["policy"] == log.policy_id,
         "policy", "enroll the current policy in its own project")
    audit, files = INVENTORY["inspect"](a.root, plan["base"], plan["candidate"], plan["outputs"])
    reasons, requirements = [], {}
    if INVENTORY["git"](a.root, "rev-parse", "--verify", "HEAD").decode("ascii").strip() != plan["candidate"]:
        reasons.append("HEAD differs from the planned Git subject. Freeze the active commit and review the new plan.")
    if audit["unknown"] or audit["missing"] or audit["unsupported"]:
        reasons.append("Inspect and bind each unknown, missing or unsupported path. Approve removals separately.")
    adopt = run_path(str(HERE / "adopt.py"))
    edits = [v.path.name for v in adopt["plan"](a.root, False, False)]
    for path, binding in plan["outputs"].items():
        try:
            skill = OUTPUTS["validate"](binding, log.policy)
            method = binding["method"]
            requested = {"python3", "git"}
            if method == "review":
                requested.add("ssh-keygen")
            if method == "model":
                requested.add("java")
            absent = [tool for tool in sorted(requested) if not shutil.which(tool)]
            if method == "lean" and not (a.lean and a.lean.is_file()):
                absent.append("--lean")
            if method == "model" and not (a.jar and a.jar.is_file()):
                absent.append("--jar")
            if method in ("lean", "model") and not (a.isolated or a.trusted_local):
                absent.append("--isolated or --trusted-local")
            requirements[path] = {"method": method, "required": sorted(requested), "missing": absent,
                                  "other_profile_tools_absent": skill["missing_tools"],
                                  "closure_sha256": skill["closure_sha256"], "excludes": skill["excludes"]}
            if absent:
                reasons.append(f"{path}: supply the required tools {absent} and replay")
        except ERRORS as exc:
            reasons.append(f"{path}: {exc}")
    keys = {name: sha(base64.b64decode(value, validate=True)) for name, value in log.policy["reviewers"].items()}
    name = plan["destination"]
    current = log.slots.get(name)
    return {"mode": plan["mode"], "maximum_claim": GUIDANCE[plan["mode"]], "destination": name,
            "generation": plan["generation"], "plan_sha256": S["identity"]("project-plan", plan),
            "reviewer_key_sha256": keys, "inventory": audit, "requirements": requirements,
            "runtime": {"python": list(sys.version_info[:3]), "sqlite": S["sqlite3"].sqlite_version},
            "instructions_pending": edits, "instructions_active": "client load requires independent observation",
            "protected_jobs": "unobserved. This registry cannot gate other writers, merges or deployments",
            "activated": bool(current and current["phase"] != "retired" and
                              S["encode"](current["plan"]) == S["encode"](plan)),
            "problems": reasons, "authority": "none"}, files


def verified(a, plan, log, files, selection):
    need(type(selection) is dict and selection.keys() == plan["outputs"].keys(), "selection",
         "supply one evidence ID per enrolled path, including unchanged consumers")
    state = K["State"](log, vars(a))
    observations = {}
    for path, binding in plan["outputs"].items():
        try:
            ref = digest(selection[path])
            if plan["version"] == 2 and ref in state.problems:
                raise ValueError(state.problems[ref])
            item = OUTPUTS["verify"](state, binding, ref, files[path], plan["destination"])
            if binding["method"] == "review":
                need(item["limitations"]["review"]["decision"] == "approve-for-stated-purpose",
                     path, "obtain explicit signed approval for this scope. Preserve dissent and limits")
            observations[path] = item
        except ERRORS as exc:
            raise ValueError(f"{path}: {exc}") from exc
    return observations, state


def command(a, log):
    op = a.action
    if op == "status":
        return report(log)
    need(log.token == digest(a.expect), "tip", "stale history. Read status and reconcile the current independent tip")
    if op == "lookup":
        selected = K["pinned"](a.selection, a.expect_selection)
        application = run_path(str(HERE / "engine_use.py"))
        identify = application["operation"]
        expected = identify(a.active, a.destination, a.worker, a.attempt, a.lease, a.operation, selected)
        old = log.publications.get(a.operation)
        status = "absent"
        if old:
            actual = identify(old["active"], old["destination"], old["worker"], old["attempt"], old["lease"],
                              old["operation"], old["selection"])
            status = "known" if actual == expected else "conflict"
        need(K["Ledger"](a.store).token == log.token, "lookup", "reconcile the changed tip")
        return {"outcome": status, "operation": a.operation, "intent": expected,
                "publication": S["identity"]("project", old) if status == "known" else None,
                "authority": "history only. A new use requires a fresh read"}
    if op == "retire":
        row = {"version": 1, "action": op, "time": now(), "policy": log.policy_id, "destination": key(a.destination),
               "active": digest(a.active), "reason": S["short"](a.reason, "reason")}
        return {"retirement": log.append("project", row)}
    plan = E["envelope"](K["pinned"](a.plan, a.expect_plan))
    audit, files = coverage(a, plan, log)
    upgraded = plan["version"] == 2
    if upgraded:
        application = run_path(str(HERE / "engine_use.py"))
        audit["contexts"] = {path: application["context"](plan, path) for path in plan["outputs"]}
        if not (a.engine_inputs and a.engine_lean and a.trusted_local):
            audit["problems"].append("Use approved local inputs, --engine-inputs, --engine-lean and --trusted-local.")
    if op == "preview":
        return audit
    need(not audit["problems"], "coverage", f"{audit['problems']} Review project preview and repeat the checks")
    name = plan["destination"]
    row = {"version": 1, "action": op, "time": now(), "policy": log.policy_id, "destination": name}

    def recheck():
        need(K["pinned"](a.plan, a.expect_plan) == plan, name, "review the changed plan")
        fresh, _ = coverage(a, plan, log)
        need(not fresh["problems"] and audit["inventory"] == fresh["inventory"], name,
             "reconcile changed inputs and recheck the complete tree")

    if op in ("activate", "publish"):
        row["version"] = plan["version"]
    if op == "activate":
        return {"active": log.append("project", {**row, "plan": plan}, recheck), "mode": plan["mode"]}
    if op == "check":
        need(plan["mode"] in ("shadow", "enforced"), name, "select shadow or enforced mode for independent replay")
    else:
        need(audit["activated"] and log.slots[name]["active"] == digest(a.active), name,
             "use the active enforced plan and generation or activate a new approved plan")
        row["active"] = a.active
    if op in ("assign", "publish"):
        row.update(worker=key(a.worker), attempt=key(a.attempt))
    if op == "assign":
        def assignable():
            recheck()
            need(a.expires > now(), name, "replace the expired assignment")

        return {"lease": log.append("project", {**row, "expires": a.expires}, assignable)}
    if op == "read":
        slot = log.slots[name]
        need(slot["phase"] == "published" and slot["operation"] == key(a.operation), name,
             "request the current published operation")
        stored = log.publications[a.operation]
        selection = stored["selection"]
    else:
        selection = K["pinned"](a.selection, a.expect_selection)
    observations, state = verified(a, plan, log, files, selection)
    result = {"outputs": observations, "plan_sha256": audit["plan_sha256"], "authority": "replay only"}
    artifacts = {path: value["artifact_sha256"] for path, value in observations.items()}
    if upgraded:
        applications, confirm = application["apply"](a, plan, log, files, selection)
        result["applications"] = applications
        result["seals"] = {path: application["seal"](plan, path, entry) for path, entry in applications.items()}
        if op == "publish":
            row["applications"] = applications
        if op == "read":
            need(stored["applications"] == applications, name,
                 "recover the original interpretation or activate a new generation")

    def eligible():
        recheck()
        if upgraded:
            confirm()
        if op != "read":
            need(K["pinned"](a.selection, a.expect_selection) == selection, name, "replay the changed evidence set")
        for ref in state.replayed:
            state.current(ref, log.evidence[ref])
        if op == "publish":
            slot = log.slots[name]
            need(slot.get("expires", 0) > now(), name, "replace the expired assignment before publication")

    if op == "publish":
        need(not any("origin" in log.evidence[ref] for ref in state.replayed), name,
             "keep cross-project evidence supervised. Permission for publication has not been established")
        row.update(time=now(), operation=key(a.operation), selection=selection,
                   lease=digest(a.lease), support=sorted(state.replayed), artifacts=artifacts)
        result.update(publication=log.append("project", row, eligible), operation=a.operation,
                      authority="committed to the private registry only")
    else:
        if op == "read":
            need(artifacts == stored["artifacts"] and sorted(state.replayed) == stored["support"],
                 name, "reconcile the published bytes and dependencies")
            result.update(operation=a.operation, authority="scoped registry read at the recorded tip only",
                          data_base64={k: base64.b64encode(S["resolve"](log.objects, v)).decode("ascii")
                                       for k, v in artifacts.items()})
        eligible()
        need(K["Ledger"](a.store).token == log.token, name, "authority advanced. Recheck the new tip")
    return result


def parser():
    p = K["PARSER"](description=__doc__, allow_abbrev=False, prog="adopt.py project")
    subs = p.add_subparsers(dest="action", required=True)
    for name in ("inspect", "preview", "check", "activate", "assign", "publish", "read", "retire", "status", "lookup"):
        q = subs.add_parser(name, allow_abbrev=False)
        if name == "inspect":
            q.add_argument("--base", required=True)
            q.add_argument("--candidate", required=True)
            q.add_argument("--root", type=Path, required=True)
            continue
        q.add_argument("--store", type=Path, required=True)
        if name == "status":
            continue
        q.add_argument("--expect", required=True)
        if name == "lookup":
            for field in ("destination", "active", "worker", "attempt", "lease", "operation", "expect-selection"):
                q.add_argument("--" + field, required=True)
            q.add_argument("--selection", type=Path, required=True)
            continue
        if name in ("assign", "publish", "read", "retire"):
            q.add_argument("--active", required=True)
        if name == "retire":
            q.add_argument("--reason", required=True)
            q.add_argument("--destination", required=True)
            continue
        for flag in ("root", "plan"):
            q.add_argument("--" + flag, type=Path, required=True)
        q.add_argument("--expect-plan", required=True)
        q.add_argument("--lean", type=Path)
        q.add_argument("--jar", type=Path)
        q.add_argument("--engine-lean", type=Path, help="Lean binary approved for the Engine interpretation.")
        q.add_argument("--engine-inputs", type=Path, help="Receiver-owned directories named by read policy digest.")
        mode = q.add_mutually_exclusive_group()
        mode.add_argument("--isolated", action="store_true")
        mode.add_argument("--trusted-local", action="store_true")
        if name in ("check", "publish"):
            q.add_argument("--selection", type=Path, required=True)
            q.add_argument("--expect-selection", required=True)
        if name in ("assign", "publish"):
            q.add_argument("--worker", required=True)
            q.add_argument("--attempt", required=True)
        if name == "assign":
            q.add_argument("--expires", type=int, required=True)
        if name == "publish":
            q.add_argument("--lease", required=True)
        if name in ("publish", "read"):
            q.add_argument("--operation", required=True)
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        if a.action == "inspect":
            result = INVENTORY["inspect"](a.root, a.base, a.candidate, {})[0]
        else:
            log = K["Ledger"](a.store)
            result = command(a, log)
            result.update(token=log.token, policy=log.policy_id)
        print(json.dumps(result, sort_keys=True))
        return 1 if result.get("problems") else 0
    except ERRORS as exc:
        print(f"NYE-PROJECT-01 {exc}. Hold the output and rerun adopt.py project preview or status.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
