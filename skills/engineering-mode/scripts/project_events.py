"""Replay the controller's local artifact registry. Every mutation is one fenced history event."""

from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
S = run_path(str(HERE / "knowledge_store.py"))
need, key, fields, integer, digest = (S[n] for n in ("need", "key", "fields", "integer", "digest"))
SLOTS, RESERVED = 8, 2


def capacity(slots, now):
    running = [n for n, slot in slots.items() if slot["phase"] == "assigned" and slot["expires"] > now]
    return {"total": SLOTS, "reserved": RESERVED, "running": sorted(running),
            "urgent": max(0, SLOTS - len(running)), "ordinary": max(0, SLOTS - RESERVED - len(running))}


def envelope(plan):
    upgraded = type(plan) is dict and plan.get("version") == 2
    need(not upgraded or "applications" in plan, "plan",
         "use version 1 for legacy plans or specify an application for every version 2 output")
    names = "version project destination mode priority policy generation base candidate outputs"
    fields(plan, names + (" applications" if upgraded else ""), "plan")
    need(type(plan["version"]) is int and plan["version"] in (1, 2), "plan", "use project plan version 1 or 2")
    for k in ("project", "destination"):
        key(plan[k], k)
    integer(plan["generation"], "generation")
    digest(plan["policy"], "policy")
    need(plan["mode"] in ("advisory", "shadow", "enforced") and plan["priority"] in ("ordinary", "urgent"),
         "plan", "select an adoption mode and an approved priority")
    need(type(plan["outputs"]) is dict and 0 < len(plan["outputs"]) <= 256, "outputs",
         "enroll between one and 256 material outputs per destination")
    if upgraded:
        run_path(str(HERE / "engine_use.py"))["validate"](plan)
    return plan


def transition(slots, attempts, publications, item, row, policy, evidence, revoked=None):
    """Use this same transition before the insert and on reconstruction. Never restore old authority on rollback."""
    action = row["action"]
    extra = {"activate": "plan", "retire": "active reason", "assign": "active worker attempt expires",
             "publish": "active lease worker attempt operation selection artifacts support"}
    need(type(action) is str and action in extra, item, "use a supported registry action")
    version = row["version"]
    upgraded = version == 2 and action in ("publish", "activate")
    if upgraded and action == "publish":
        extra[action] += " applications"
    fields(row, "version action policy destination time " + extra[action], item)
    name, now = key(row["destination"]), integer(row["time"], "time")
    need(type(version) is int and (version == 1 or upgraded) and row["policy"] == policy, name,
         "require the current policy and a supported event version")
    slot = slots.get(name)
    if action == "activate":
        plan = envelope(row["plan"])
        need(plan["version"] == version and (not slot or version >= slot["plan"]["version"]), name,
             "preserve Engine requirements across generations and rollback")
        need(plan["policy"] == policy and plan["mode"] == "enforced" and name == plan["destination"], name,
             "approve an enforced plan for this destination")
        need(not slot or slot["plan"]["generation"] < plan["generation"], name,
             "provide a strictly newer generation, even when restoring an older contract")
        slots[name] = {"active": item, "plan": plan, "phase": "ready", "since": now}
        return
    need(slot and slot["phase"] != "retired" and slot["active"] == row["active"], name,
         "use the active generation. Reconcile project status with the controller")
    if action == "retire":
        S["short"](row["reason"], "reason")
        slot.update(phase="retired", ended=item)
        return
    worker, attempt = key(row["worker"], "worker"), key(row["attempt"], "attempt")
    need(slot["phase"] != "published", name, "already published. Read the operation before approving another generation")
    if action == "assign":
        need(now < integer(row["expires"], "expires") <= now + 86400, name, "choose an unexpired lease up to one day")
        need(attempt not in attempts, name, "never recycle a worker attempt")
        other = {n: v for n, v in slots.items() if n != name}
        need(capacity(other, now)[slot["plan"]["priority"]] > 0, name,
             "deferred for capacity. Preserve the immutable evidence and retry after reconciling active leases")
        slot.update(phase="assigned", lease=item, worker=worker, attempt=attempt, expires=row["expires"])
        attempts.add(attempt)
        return
    need(slot["phase"] == "assigned" and all(row[n] == slot[n] for n in ("lease", "worker", "attempt"))
         and now < slot["expires"], name, "replaced or expired worker. Reconsider the evidence under a new assignment")
    op = key(row["operation"], "operation")
    need(op not in publications, op, "already recorded. Read the original operation")
    selected = row["selection"]
    need(selected.keys() == row["artifacts"].keys() == slot["plan"]["outputs"].keys() and
         set(selected.values()) <= set(row["support"]) <= evidence.keys(), name,
         "require the complete output and support set")
    for path, value in row["artifacts"].items():
        need(digest(value) in evidence[selected[path]]["files"].values(), path, "store only the replayed bytes")
    need(version == slot["plan"]["version"], name, "use the publication protocol of the active plan")
    if upgraded:
        need(revoked is not None, name, "reconstruct all withdrawals before publication")
        for ref in selected.values():
            proof = evidence[ref]
            need(not S["dependencies"](ref, proof).intersection(revoked) and not proof["using"] and
                 proof["method"] == "lean" and not proof["result"]["axioms"] and "origin" not in proof, name,
                 "restore the active standalone local Lean proof or reapply under a new plan")
        run_path(str(HERE / "engine_use.py"))["reconcile"](slot["plan"], row)
    slot.update(phase="published", operation=op, publication=item)
    publications[op] = row
