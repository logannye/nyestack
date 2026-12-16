"""Resume the controller's routing decisions. A handoff still requires independent acceptance."""

from hashlib import sha256
import json
import time
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
ROUTE = run_path(str(HERE / "route.py"))
GATE = ROUTE["GATE"]
DELIVERY = GATE["delivery_api"]()
STORE = run_path(str(HERE / "session_store.py"))
transact = STORE["transact"]
STAGES = {"work": None, "integration": "combined-acceptance",
          "release": "release-artifact", "rollout": "live-exposure"}
INPUTS = ("task", "policy", "requirements", "signal", "authority")


def require(condition, remedy):
    if not condition:
        raise ValueError(remedy)


def transition(active, edges, event):
    """Apply one event to a validated roster. Whole assignments share one review and lifetime."""
    result = active.copy()
    kind = event["kind"]
    if kind == "reopen":
        names = {event["skill"]}
        require(names <= active.keys(), "Choose an active decision to reopen.")
        while True:
            group = {active[n]["assignment"] for n in names if active[n]}
            affected = {n for n, row in active.items() if row and row["assignment"] in group}
            affected.update(e["then"] for e in edges if e["first"] in names)
            if affected <= names:
                break
            names.update(affected)
        result.update(dict.fromkeys(names))
        return result

    key = event["assignment"]
    peers = {n for n, row in active.items() if row and row["assignment"] == key}
    if kind == "assign":
        skills = set(event["skills"])
        require(skills and skills <= active.keys() and len(skills) == len(event["skills"]),
                "Select distinct required guides from status. Refresh to add a decision.")
        require(not peers and all(active[n] is None for n in skills),
                "An assignment already owns a decision. Use reopen before reassignment.")
        for edge in edges:
            n = edge["first"]
            if edge["then"] in skills:
                require(active[n] and active[n]["status"] == "pass",
                        f"Review {n} before assigning {edge['then']}.")
        state = "assigned"
    else:
        require(kind == "record" and peers and all(active[n]["status"] == "assigned" for n in peers),
                "Assignment is stale or already reviewed. Read status before recording a result.")
        skills = peers
        state = event["verdict"]
        require(state in ("pass", "fail"), "Use pass or fail for a completed review.")
    result.update({n: {"assignment": key, "status": state} for n in skills})
    return result


def label(value):
    return DELIVERY["assignment_id"](value)


def oid(value):
    return DELIVERY["require_digest"](value, DELIVERY["GIT_OID"], "subject or tree object ID")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def task_digest(path):
    text = Path(path).read_text(encoding="utf-8")
    require(text.strip(), "Supply a nonempty controller task.")
    return sha256(text.encode()).hexdigest()


def inputs(config):
    hashes = {k: digest(config[k]) for k in INPUTS if k in config}
    for module in ("session", "session_store", "gate_arguments", "worker_delivery", "skill_gate", "registry", "route"):
        hashes[module] = digest(HERE / (module + ".py"))
    return hashes


def watched_inputs(config, skills):
    """Bind declared local dependencies when work is checkpointed, assigned or observed."""
    pins = {}
    for name, paths in config.get("watch", {}).items():
        if name in skills:
            for path in paths:
                file = Path(path)
                require(file.is_file() and not file.is_symlink(),
                        f"{path} unavailable for {name}. Restore a regular input file and recheck.")
                with file.open("rb") as stream:
                    fingerprint = sha256()
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        fingerprint.update(block)
                pins[path] = fingerprint.hexdigest()
    return pins


def bind_support(route, config):
    """Only the controller declares support. Do not infer dependencies from text or suggestions."""
    names = set(route["required"])
    for name in config.get("watch", {}):
        require(name in names, f"Cannot watch inactive {name}. Confirm or require the decision.")
    for pair in config.get("support", []):
        consumer, sep, provider = pair.partition("=")
        require(sep and consumer in names and provider in names and consumer != provider,
                f"Invalid support {pair}. Use CONSUMER=PROVIDER with two distinct required guides.")
        edge = {"first": provider, "then": consumer}
        if edge not in route["ordering"]:
            route["ordering"].append(edge)
    if config.get("support"):
        try:
            order = ROUTE["REG"]["ordered"](names, route["ordering"])
        except ValueError as exc:
            raise ValueError("Support cycle. Check --support and the existing prerequisite order.") from exc
        route["required"] = order
        by_name = {row["skill"]: row for row in route["decisions"]}
        route["decisions"] = [by_name[name] for name in order]
        route["gate_args"] = [arg for name in order for arg in ("--require", name)]


def snapshot(config, retain=()):
    """Recompute from the trusted task, policy, planned paths and supplied reports."""
    before = inputs(config)
    task_digest(config["task"])
    data, rev = ROUTE["REG"]["load"]()
    report = ROUTE["from_gate"](Path(config["requirements"])) if "requirements" in config else None
    result = ROUTE["plan"](
        data, rev, Path(config["task"]).read_text(encoding="utf-8"),
        assigned=config["assigned"], facts=config["facts"], paths=config["paths"],
        policy=Path(config["policy"]), report=report,
        signal=Path(config["signal"]).read_text(encoding="utf-8") if "signal" in config else "")
    require(before == inputs(config), "Routing inputs changed during planning. Freeze the files and retry.")
    missing = set(retain) - set(result["required"])
    if missing:
        config = dict(config, assigned=sorted(set(config["assigned"]) | missing))
        return snapshot(config)
    bind_support(result, config)
    version = 2 if config.get("support") or config.get("watch") else 1
    plan = {"version": version, "kind": "plan", "config": config, "digests": before, "route": result}
    if "authority" in config:
        plan["version"] = 3
        authorize(plan)
    return plan


def replan(args, old):
    config = old["config"].copy() if old else {"owner": label(args.owner), "paths": [], "facts": [], "assigned": []}
    for k in INPUTS:
        if getattr(args, k) is not None:
            config[k] = str(getattr(args, k).absolute())
    if args.authority or args.gate_plan:
        require(args.authority and args.gate_plan, "Pin both --authority and --gate-plan for strict review.")
        config["gate_plan"] = DELIVERY["require_digest"](args.gate_plan, DELIVERY["SHA256"], "gate plan SHA-256")
    if args.subject is not None:
        config["subject"] = oid(args.subject)
    if args.stage is not None:
        config["stage"] = args.stage
    if old and "requirements" in old["config"] and any(
            old["config"][k] != config[k] for k in ("subject", "stage", "policy")):
        require(args.requirements, "Rerun the protected controller and supply current --requirements.")
    stage_fact = STAGES[config["stage"]]
    facts = [*args.fact, stage_fact] if stage_fact else args.fact
    for key, values in (("paths", args.path), ("facts", facts), ("assigned", args.require)):
        config[key] = sorted(set(config[key]).union(values))
    if args.support or args.watch:
        require(config["stage"] == "work", "Declare inputs and support during work, before promotion.")
        config["support"] = sorted(set(config.get("support", [])).union(args.support))
        watch = dict(config.get("watch", {}))
        for value in args.watch:
            name, _, raw = value.partition("=")
            require(raw and name, "Use --watch SKILL=FILE for an independently pinned input.")
            watch[name] = sorted(set(watch.get(name, [])) | {str(Path(raw).absolute())})
        config["watch"] = watch
        watched_inputs(config, watch)
    fresh = snapshot(config, old["route"]["required"] if old else ())
    if old:
        if fresh == old:
            return {"kind": "recheck", "reason": label(args.reason)}
        fresh["reason"] = label(args.reason)
    return fresh


def replay(events):
    plan = None
    assignments, reviews, active = {}, {}, {}
    for event in events:
        kind = event["kind"]
        if kind == "plan":
            require(event["version"] in (1, 2, 3), "Use a compatible session reader.")
            plan = {k: v for k, v in event.items() if k != "reason"}
            active = dict.fromkeys(plan["route"]["required"])
            assignments, reviews = {}, {}
        elif kind not in ("recheck", "checkpoint", "publish"):
            require(plan is not None, "Missing initial plan. Recover the original session.")
            edges = plan["route"]["ordering"]
            if kind == "reopen":
                edges = edges + [{"first": r["with"], "then": row["skill"]}
                                 for row in plan["route"]["decisions"] for r in row["reasons"] if "with" in r]
            if kind == "observe":
                active = transition(active, edges, dict(event, kind="assign"))
                active = transition(active, edges, dict(event, kind="record"))
                assignments[event["assignment"]] = reviews[event["assignment"]] = event
            else:
                active = transition(active, edges, event)
                if kind == "assign":
                    assignments[event["assignment"]] = event
                if kind == "record":
                    reviews[event["assignment"]] = event
    require(plan is not None, "Missing plan. Recover the original session.")
    return plan, active, assignments, reviews


def stale(plan, active, assignments, reviews):
    """Recheck the controller's actual files before consuming a prior decision."""
    issues = []
    try:
        if snapshot(plan["config"]) != plan:
            issues.append("Plan inputs changed. Run refresh before continuing.")
    except (OSError, ValueError) as exc:
        issues.append(f"Cannot recheck plan. Restore the inputs or refresh. {exc}")
    for key in sorted({r["assignment"] for r in active.values() if r}):
        assignment = assignments[key]
        review = reviews.get(key)
        try:
            if plan["version"] == 3:
                require(assignment["expires"] > int(time.time()), "Assignment lease expired.")
            if "input_sha256" in assignment:
                require(watched_inputs(plan["config"], assignment["skills"]) == assignment["input_sha256"],
                        "Watched input changed.")
            if "task" in assignment:
                require(task_digest(assignment["task"]) == assignment["task_sha256"], "Worker task changed.")
            if review:
                for field in ("evidence", "delivery"):
                    if field in review:
                        require(digest(review[field]) == review[field + "_sha256"], f"{field} changed.")
        except (OSError, ValueError) as exc:
            issues.append(f"{key} {exc} Restore the original or reopen {assignment['skills'][0]}.")
    return issues


def make_assignment(args, plan):
    task = str(args.task.absolute())
    config = plan["config"]
    require(set(args.path) <= set(config["paths"]), "Refresh with all planned paths before assigning them.")
    before = task_digest(task)
    data, _ = ROUTE["REG"]["load"]()
    local = ROUTE["resolve"](data, Path(task).read_text(encoding="utf-8"), [], args.skill,
                             Path(config["policy"]), args.path, None)
    missing = sorted(local.keys() - set(args.skill))
    require(not missing, f"Slice requires {missing}. Refresh the plan and include these guides with --skill.")
    require(before == task_digest(task), "Worker task changed. Freeze it and retry.")
    grant = {"kind": "assign", "worker": label(args.worker), "assignment": args.expect,
            "skills": args.skill, "paths": sorted(set(args.path)), "task": task, "task_sha256": before}
    if plan["version"] == 3:
        authority = authorize(plan)
        ttl = 3600 if args.ttl is None else args.ttl
        require(1 <= ttl <= 86400, "Assign a lease of 1 to 86400 seconds.")
        require(authority["reviewer"].casefold() != grant["worker"].casefold(), "Separate worker and reviewer.")
        grant.update(generation=authority["generation"], expires=min(int(time.time()) + ttl, authority["expires"]))
    else:
        require(args.ttl is None, "Leases require a bound authority and gate plan.")
    return grant


def authorize(plan):
    authority, fingerprint = DELIVERY["authority"](plan["config"]["authority"])
    require(fingerprint == plan["digests"]["authority"], "Review authority changed. Refresh and obtain new reviews.")
    require(authority["expires"] > int(time.time()), "Review authority expired. Renew and refresh the controller.")
    require(set(authority["claims"]) == set(plan["route"]["required"]),
            "Pin exactly one review claim for every required guide. Refresh after routing.")
    return authority


def signed_review(args, plan, grant, event):
    config = authorize(plan)
    require(args.command in ("challenge", "record") and args.result_repo,
            "Bound work requires a delivered assignment, its result repository and an independent signed review.")
    require(args.reviewer == config["reviewer"], "Use the authorized reviewer for this assignment.")
    require(grant["expires"] > int(time.time()), "Assignment expired. Reopen and review a new assignment.")
    event["repo"] = str(args.result_repo.resolve(strict=True))
    statement = DELIVERY["review_statement"](GATE, plan, grant, event, config, event["repo"])
    if args.command == "record":
        require(args.signature, "Obtain a signature from the assigned observer for the exact challenge.")
        signature = args.signature.read_text(encoding="ascii")
        DELIVERY["verify_review"](config, statement, signature)
        event.update(statement=statement, signature=signature)
    return statement


def publication(path, expected, gate_plan, observations, recompute):
    """Append a use decision exactly once at the private local destination, under the session write lock."""
    context = gate_plan["context"]
    binding = context["handoff"]

    def prepare(events):
        plan, active, assignments, reviews = replay(events)
        config = plan["config"]
        require(plan["version"] == 3 and config["gate_plan"] == gate_plan["plan_sha256"],
                "This session lacks a current binding. Refresh for the exact gate plan.")
        authority = authorize(plan)
        stage = {"integration": "merge", "release": "release", "rollout": "rollout"}.get(config["stage"])
        require(stage == gate_plan["stage"] and config["subject"] == gate_plan["subject"]["tree"]
                and authority["generation"] == context["generation"] and authority["target"] == context["target"]
                and plan["digests"]["authority"] == binding["authority_sha256"],
                "Wrong subject, authority, generation, target or stage. Refresh the protected plan.")
        require(set(gate_plan["skills"]) <= set(active) and active and not plan["route"]["unapplied_facts"]
                and all(row and row["status"] == "pass" for row in active.values()),
                "Complete assigned independent checks for every required guide before publication.")
        require(not any(e["kind"] == "publish" and (e["operation"] == binding["operation"]
                        or e["plan_sha256"] == config["gate_plan"]) for e in events),
                "Operation or plan already published. Inspect history before retrying.")
        current = sorted({row["assignment"] for row in active.values()})
        signed = []
        for key in current:
            grant, review = assignments[key], reviews[key]
            require(grant["kind"] == "assign" and review["kind"] == "record"
                    and review["verdict"] == "pass" and review["result_tree"] == config["subject"],
                    "Require signed assignments on this combined subject.")
            claim = DELIVERY["review_statement"](GATE, plan, grant, review, authority, review["repo"])
            require(claim == review["statement"], "Reopen the changed assignment.")
            DELIVERY["verify_review"](authority, claim, review["signature"])
            signed.append(sha256(DELIVERY["canonical"](claim)).hexdigest())
        require(not stale(plan, active, assignments, reviews), "Session inputs changed. Refresh and rerun review.")
        require(recompute() == gate_plan, "Gate plan changed. Rerun on current inputs before publication.")
        now = int(time.time())
        require(all(assignments[key]["expires"] > now for key in current), "An assignment expired. Reopen it.")
        return {"kind": "publish", "operation": binding["operation"], "target": context["target"],
                "subject": config["subject"], "stage": stage, "generation": context["generation"],
                "plan_sha256": config["gate_plan"], "observations_sha256": observations,
                "review_sha256": signed, "assignments": current, "decided_at": now}

    return STORE["publish_once"](path, expected, prepare)


def review(args, plan, assignments):
    event = {"kind": args.command, "reviewer": label(args.reviewer), "verdict": args.verdict,
             "evidence": str(args.evidence.absolute())}
    require(args.evidence.is_file(), "Supply a regular file with the independent observation.")
    evidence = args.evidence.read_bytes()
    require(evidence.strip(), "The observation is empty. Supply independent evidence.")
    try:
        decoded = json.loads(evidence)
    except (ValueError, UnicodeError):
        decoded = None
    require(not (isinstance(decoded, dict) and DELIVERY["FIELDS"] <= decoded.keys()),
            "A delivery receipt only records supplied guides. Provide an independent result.")
    event["evidence_sha256"] = sha256(evidence).hexdigest()
    if args.command == "observe":
        require(plan["version"] != 3, "Bound work requires separate guide delivery and signed review.")
        config = plan["config"]
        require(not GATE["rules"](Path(config["policy"]))[1],
                "Policy requires delivery. Assign the work and use record with its receipt.")
        worker = config["owner"]
        event.update(assignment=args.expect, skills=[args.skill], worker=worker)
    else:
        require(args.assignment in assignments, "Unknown assignment. Read status for current assignments.")
        assignment = assignments[args.assignment]
        worker = assignment["worker"]
        delivery = str(args.delivery_log.absolute())
        hashes = {r["skill"]: r["guide_sha256"] for r in plan["route"]["decisions"]
                  if r["skill"] in assignment["skills"]}
        require(assignment["kind"] == "assign", "Use the receipt for a delegated assignment.")
        receipt = DELIVERY["verify_delivery"](delivery, args.assignment, hashes, oid(args.result_tree))
        require(receipt["task_sha256"] == assignment["task_sha256"], "Receipt describes a different task. Reopen it.")
        require(receipt["guide_sha256"] == hashes, "Unexpected delivered guides. Refresh the assignment.")
        require(plan["config"]["stage"] == "work" or args.result_tree == plan["config"]["subject"],
                "This stage requires review on the combined subject tree. Refresh and recheck.")
        event.update(assignment=args.assignment, delivery=delivery, delivery_sha256=digest(delivery),
                     result_tree=args.result_tree)
        require(event["delivery_sha256"] != event["evidence_sha256"],
                "Guide delivery cannot establish the result. Supply a separate check.")
        require(DELIVERY["read_delivery"](delivery) == receipt, "Receipt changed. Recover the controller copy.")
    require(worker.casefold() != event["reviewer"].casefold(), "An independent reviewer must check the result.")
    if plan["version"] == 3:
        statement = signed_review(args, plan, assignment, event)
        if args.command == "challenge":
            return statement
    elif args.command == "challenge" or getattr(args, "result_repo", None) or getattr(args, "signature", None):
        raise ValueError("Start or refresh with --authority and --gate-plan before requesting signed reviews.")
    return event


def update(args, events):
    plan, active, assignments, reviews = replay(events)
    if args.command == "refresh":
        return replan(args, plan)
    if args.command == "checkpoint":
        require(plan["config"]["stage"] == "work" and args.skill in active and active[args.skill] is None,
                "Checkpoint an open local decision at the work stage.")
        require(0 < len(args.next.strip()) <= 500 and args.next.isprintable(),
                "Give a short, single-line next check without sensitive data.")
        require(not stale(plan, active, assignments, reviews), "Read status and resolve stale evidence first.")
        return dict(kind="checkpoint", skill=args.skill, next_check=args.next,
                    input_sha256=watched_inputs(plan["config"], [args.skill]))
    if args.command == "reopen":
        event = {"kind": "reopen", "skill": args.skill, "reason": label(args.reason)}
    else:
        require(not plan["route"]["unapplied_facts"],
                "Resolve the unapplied facts with refresh before assigning or reviewing work.")
        issues = stale(plan, active, assignments, reviews)
        require(not issues, " ".join(issues))
        if args.command == "assign":
            event = make_assignment(args, plan)
        else:
            event = review(args, plan, assignments)
            require(all(e.get("evidence_sha256") != event["evidence_sha256"] for e in events),
                    "Observation already used. Record a fresh check with its subject and assignment or decision.")
    if args.command in ("observe", "assign") and plan["config"].get("watch"):
        event["input_sha256"] = watched_inputs(plan["config"], event["skills"])
    replay([*events, event])
    return event


def dispatch_args(grant, active):
    return ["--assignment", grant["assignment"], "--task", grant["task"],
            *[x for p in grant["paths"] for x in ("--path", p)],
            *[x for n in active if n in grant["skills"] for x in ("--require", n)]]


def summary(args, token, events):
    plan, active, assignments, reviews = replay(events)
    config, route = plan["config"], plan["route"]
    issues = stale(plan, active, assignments, reviews)
    pending = [n for n, r in active.items() if not r or r["status"] != "pass"]
    if not active:
        issues.append("No mandatory guides. Inspect the route or use ordinary project checks.")
    if route["unapplied_facts"]:
        issues.append("Resolve the unapplied facts before handoff. Refresh with the missing decisions.")
    if args.command == "challenge":
        require(not issues, " ".join(issues))
        require(any(row and row["assignment"] == args.assignment and row["status"] == "assigned"
                    for row in active.values()), "Request a challenge for the current pending assignment.")
        return review(args, plan, assignments)
    if args.command == "handoff":
        require(config["subject"] == oid(args.subject) and config["stage"] == args.stage,
                "Wrong subject or stage. Refresh and check the current candidate.")
        require(not issues, " ".join(issues))
        require(not pending, f"Still pending {pending}. Review the current attempts before handoff.")
    result = {"version": 1, "token": token, "event_count": len(events), "owner": config["owner"],
              "stage": config["stage"], "subject": config["subject"], "required": route["required"],
              "pending": list(active) if issues else pending, "issues": issues,
              "roster": {n: dict(row, worker=assignments[row["assignment"]]["worker"]) if row else None
                         for n, row in active.items()},
              "acceptance": "requires independent checks"}
    if plan["version"] == 3:
        result.update(authority_sha256=plan["digests"]["authority"], gate_plan=config["gate_plan"],
                      prior_uses=[e["operation"] for e in events if e["kind"] == "publish"])
    if args.command in ("start", "refresh", "status", "checkpoint", "reopen"):
        waiting = {n: [e["first"] for e in route["ordering"] if e["then"] == n and e["first"] in pending]
                   for n in pending if not active[n]}
        result["ready"] = [] if issues else [n for n, deps in waiting.items() if not deps]
        if config.get("support") or config.get("watch"):
            result.update(support=config["support"], watch=config["watch"])
        result["next_checks"] = {row["skill"]: row["evidence"] for row in route["decisions"]
                                 if row["skill"] in result["ready"]}
        # Progress notes never change review state. A changed plan or reopen retires old notes.
        notes = {}
        for event in reversed(events):
            if event["kind"] in ("plan", "reopen"):
                break
            if event["kind"] == "checkpoint" and active[event["skill"]] is None:
                name = event["skill"]
                if name in notes:
                    continue
                try:
                    unchanged = event["input_sha256"] == watched_inputs(config, [name])
                except (ValueError, OSError):
                    unchanged = False
                notes[name] = {"inputs_unchanged": unchanged, "next_check": event["next_check"] if unchanged
                               else "Inputs changed or unavailable. Recheck from the source."}
        result["checkpoints"] = notes
        result["waiting"] = {n: deps for n, deps in waiting.items() if deps}
        result["attempts"] = {key: dispatch_args(assignments[key], active)
                              for key in {r["assignment"] for r in active.values()
                                          if r and r["status"] == "assigned"} if not issues}
        result.update(facts=config["facts"], unapplied_facts=route["unapplied_facts"],
                      inspect=[x["skill"] for x in route["inspect"]], questions=route["questions"],
                      ordering=route["ordering"])
    if args.command == "assign":
        grant = events[-1]
        result["assignment"] = grant["assignment"]
        if not issues:
            result["dispatch_args"] = dispatch_args(grant, active)
    if args.command == "history":
        result["events"] = events
    if args.command == "handoff":
        keys = sorted({row["assignment"] for row in active.values()})
        result["assignments"] = {k: assignments[k] for k in keys}
        result["reviews"] = {k: reviews[k] for k in keys}
        result["inputs"] = config
        result["digests"] = plan["digests"]
        result["route"] = route
        result["gate_args"] = route["gate_args"]
    return result


def main():
    parser = ROUTE["PARSER"](description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    reads = {"status", "history", "handoff", "challenge"}
    for name, help_text in (
            ("start", "freeze a route in a new private session"),
            ("status", "read current assignments, next decisions and drift"),
            ("history", "inspect earlier plans, reviews and attempts"),
            ("refresh", "replan after new facts or a change of subject"),
            ("assign", "reserve decisions and produce dispatch arguments"),
            ("challenge", "print the exact review payload for an independent observer"),
            ("record", "bind independent review and a controller receipt"),
            ("checkpoint", "save an unfinished local decision without a verdict"),
            ("observe", "record a separate review of an unassigned local decision"),
            ("reopen", "invalidate a group and dependent decisions"),
            ("handoff", "export reviewed work for independent acceptance")):
        p = commands.add_parser(name, help=help_text, allow_abbrev=False)
        p.add_argument("--db", type=Path, required=True)
        if name not in ("start", "status", "history"):
            p.add_argument("--expect", required=True, help="latest controller token")
        if name in ("start", "refresh", "handoff"):
            p.add_argument("--subject", required=name != "refresh", help="full tree ID or input digest")
            p.add_argument("--stage", choices=STAGES, required=name != "refresh")
        if name in ("start", "refresh", "assign"):
            p.add_argument("--task", type=Path, required=name != "refresh")
            p.add_argument("--path", action="append", default=[])
        if name in ("start", "refresh"):
            p.add_argument("--support", action="append", default=[], metavar="CONSUMER=PROVIDER",
                           help="require current evidence for a premise of this decision")
            p.add_argument("--watch", action="append", default=[], metavar="SKILL=FILE",
                           help="recheck a declared local input before reusing a review")
            p.add_argument("--policy", type=Path, required=name == "start")
            p.add_argument("--requirements", type=Path)
            p.add_argument("--authority", type=Path, help="trusted reviewer, expiry, generation and output claims")
            p.add_argument("--gate-plan", help="digest of the protected consumer plan")
            p.add_argument("--signal", type=Path)
            p.add_argument("--fact", action="append", default=[])
            p.add_argument("--require", action="append", default=[])
        if name == "start":
            p.add_argument("--owner", required=True)
        if name in ("reopen", "refresh"):
            p.add_argument("--reason", required=True)
        if name == "assign":
            p.add_argument("--worker", required=True)
            p.add_argument("--ttl", type=int, help="lease in seconds for signed work")
            p.add_argument("--skill", action="append", required=True)
        if name == "checkpoint":
            p.add_argument("--next", required=True, help="next check to perform, never an approval")
        if name in ("observe", "reopen", "checkpoint"):
            p.add_argument("--skill", required=True)
        if name in ("observe", "record", "challenge"):
            p.add_argument("--reviewer", required=True)
            p.add_argument("--verdict", choices=("pass", "fail"), required=True)
            p.add_argument("--evidence", type=Path, required=True)
        if name == "record":
            p.add_argument("--signature", type=Path, help="detached nyestack-review-v1 OpenSSH signature")
        if name in ("record", "challenge"):
            p.add_argument("--result-repo", type=Path, help="resolve the actual tracked outputs under review")
            p.add_argument("--assignment", required=True)
            p.add_argument("--delivery-log", type=Path, required=True)
            p.add_argument("--result-tree", required=True)
    args = parser.parse_args()
    try:
        callback = None
        if args.command == "start":
            initial = replan(args, None)

            def callback(events):
                return initial
        elif args.command not in reads:
            def callback(events):
                return update(args, events)

        token, events = transact(args.db, getattr(args, "expect", None), callback)
        result = summary(args, token, events)
        if args.command == "challenge":
            print(DELIVERY["canonical"](result).decode("ascii"), end="")
        else:
            print(json.dumps(result, indent=2, sort_keys=True))
    except (ValueError, OSError, RecursionError, KeyError, TypeError) as exc:
        parser.exit(2, f"NYE-SESSION-001 {args.db} {args.command} failed. {exc}\n")


if __name__ == "__main__":
    main()
