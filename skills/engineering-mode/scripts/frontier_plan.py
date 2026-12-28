"""Turn approved native method views into resumable, proposal-only structural search assignments."""

from collections import defaultdict
import re

import method_work
from engine_io import MIB, encode, exact, key, natural, pin, require
from frontier_work import PAGE, compare, rigid
from work_shape import array, parse, signature

SCHEMA = "nyestack.frontier/1"
MAX_INPUT = 16 * MIB
MAX_JOBS = 65536
MAX_SOURCES = 16384


def positive(x, bound, field):
    require(type(x) is int and 1 <= x <= bound, field, f"Choose an integer from 1 through {bound}.")
    return x


def actor(value, field):
    require(type(value) is str and re.fullmatch("[a-z][a-z0-9-]{0,62}", value), field,
            "Use a short lower-case worker or host name from the controller's roster.")
    return value


def dispatch(policy):
    exact(policy, "workers capacity per_host lease_seconds max_attempts credits chunk", "dispatch")
    for field, maximum in (("capacity", MAX_JOBS), ("per_host", MAX_JOBS), ("lease_seconds", 86400),
                           ("max_attempts", 64), ("credits", 2**31 - 1), ("chunk", PAGE)):
        positive(policy[field], maximum, "dispatch." + field)
    roster = policy["workers"]
    require(type(roster) is dict and 0 < len(roster) <= MAX_JOBS, "dispatch.workers",
            "Provide the approved worker-to-host grants for this one visibility scope.")
    for name, grant in roster.items():
        actor(name, "worker")
        exact(grant, "host slots", "grant")
        actor(grant["host"], "host")
        positive(grant["slots"], MAX_JOBS, "grant.slots")


def same_meaning(spec):
    """One ledger may progress in time, never change its meaning or widen its visibility scope."""
    view = spec["view"]
    return key([SCHEMA, view["run"], view["consumer"], view["purpose"], view["theory"],
                view["signature"], view["tools"], view["provider"], spec["fixed"], view["current"]["gate"]["scope"]])


def questions(notes, clients):
    require(type(notes) is dict and notes.keys() == clients.keys() and clients, "questions",
            "Describe every external request exactly once, even if two goals coincide.")
    for row in notes.values():
        exact(row, "context answer_type acceptance domains", "question")
        for field in ("context", "answer_type", "acceptance"):
            pin(row[field], "question." + field)
        require(method_work.unique(row["domains"], "question.domains", 32) and
                all(t.isprintable() and len(t) <= 128 for t in row["domains"]), "question.domains",
                "Supply bounded domain labels for navigation only.")


def sources(spec, reader, sig, history, live, versions):
    """Only usable declarations with every named local dependency still visible may enter the search."""
    catalog = {}
    for i, source in enumerate(array(spec["library"], MAX_SOURCES, "library")):
        where = f"library[{i}]"
        exact(source, "reader version origin profile pattern premises requires state", where)
        require(source["reader"] == reader, where, "Export only records authorized for this request scope.")
        for field in ("version", "origin"):
            pin(source[field], where + "." + field)
        name = source["version"]
        require(name not in versions, where, "Give each declaration a distinct immutable version.")
        versions[name] = (key({k: v for k, v in source.items() if k != "state"}), source["state"])
        method_work.profile(source["profile"], where + ".profile")
        variables = {}
        require(type(source["pattern"]) is list, where, "Use a conclusion with at least one fixed constructor.")
        parse(sig, source["pattern"], where + ".pattern", variables=variables)
        bound = variables.copy()
        for j, q in enumerate(array(source["premises"], 16, where + ".premises")):
            parse(sig, q, f"{where}.premises[{j}]", variables=variables)
        require(bound == variables, where, "Bind every premise variable in the supplied conclusion.")
        dependencies = method_work.unique(source["requires"], where + ".requires", 32)
        require(set(dependencies) <= history.keys(), where, "Include every dependency in the local evidence view.")
        require(source["state"] in ("usable", "unknown", "withdrawn", "opposed"), where, "Declare the current state.")
        if source["state"] == "usable" and set(dependencies) <= live.keys():
            catalog[name] = source
    return catalog


def obligations(projected, notes, at):
    groups = {}

    def add(external, goal, method, position, within=True):
        contract = projected["clients"][external]["profile"]
        context = notes[external]["context"]
        answer, acceptance = notes[external]["answer_type"], notes[external]["acceptance"]
        group = key([projected["scope"], context, answer, acceptance, contract, goal])
        row = groups.setdefault(group, dict(profile=contract, goal=goal, context=context,
                                           answer_type=answer, acceptance=acceptance, uses=[]))
        client = projected["clients"][external]
        in_budget = at < client["deadline"] and client["spent"] < client["budget"]
        row["uses"].append(dict(external=external, method=method, position=position,
                                schedulable=in_budget and within))

    for external, request in projected["clients"].items():
        # Retain an independent direct route even if no method fits or all selected ports are live.
        add(external, request["goal"], None, None)
        for option in request["offers"]:
            for port in option.get("ports", ()):
                if not port["live"]:
                    add(external, port["goal"], option["method"], port["position"], option["within"])
    return groups


def bucket(signature_table, row, term):
    root = signature_table[row[term][0]]
    # Unequal observation contracts, result sorts or ordered argument sorts can never match.
    return key([row["profile"], root])


def partition(spec, groups, catalog):
    """Store each candidate page once even when a thousand different waiting uses need it."""
    sig = spec["view"]["signature"]
    chunk = spec["dispatch"]["chunk"]
    index = defaultdict(list)
    for version, source in sorted(catalog.items()):
        index[bucket(sig, source, "pattern")].append(version)
    pages, jobs, targets = {}, [], {}
    def urgency(group):
        owners = {u["external"] for u in groups[group]["uses"] if u["schedulable"]}
        return -len(owners), group

    # Visit one page per target before the next round. Repeated premises never multiply the priority.
    for group in sorted(groups, key=urgency):
        target = groups[group]
        if not any(u["schedulable"] for u in target["uses"]):
            continue
        targets[group] = dict(goal=target["goal"], signature=sig, fixed=spec["fixed"])
        band = bucket(sig, target, "goal")
        members = index[band]
        require(len(jobs) + (len(members) + chunk - 1) // chunk <= MAX_JOBS, "frontier",
                "Split into independently approved work scopes before exceeding the job limit.")
        for start in range(0, len(members), chunk):
            page = band + "-" + str(start)
            if page not in pages:
                keys = members[start:start + chunk]
                pages[page] = dict(versions=keys, patterns=[catalog[k]["pattern"] for k in keys])
            jobs.append((start, group, page))
    jobs.sort(key=lambda job: job[0])
    return targets, pages, [(group, page) for _, group, page in jobs]


def prepare(spec, installed):
    exact(spec, "schema view questions fixed library dispatch", "input")
    require(spec["schema"] == SCHEMA, "schema", "Use the supported frontier manifest.")
    dispatch(spec["dispatch"])
    view = spec["view"]
    require(view["provider"] == installed and view["previous"] is None, "view",
            "Use this provider and one current view. The controller supplies the previous view on advance.")
    require(len(encode(view)) < MIB, "view", "Keep the native work view within its 1 MiB replay bound.")
    snap = view["current"]
    natural(snap["epoch"], "epoch")
    for name in ("lean", "leanchecker"):
        pin(view["tools"][name], "tools." + name)
    sig = signature(view["signature"])
    rigid(sig, spec["fixed"])
    reader = key([view[n] for n in ("run", "consumer", "purpose", "theory")])
    for field in ("methods", "evidence"):
        for item in array(snap[field], 128, field):
            require(item["reader"] == reader, field, "Remove unauthorized inputs before building the manifest.")
    # Preserve the installed planner's own bounds, version and shared-variable checks.
    projected, _, _ = method_work.prepare(view)
    questions(spec["questions"], projected["clients"])
    history, live = method_work.current_rows(snap, reader, sig)
    versions = {}
    for item in [*snap["methods"], *snap["evidence"]]:
        body = item["body"]
        version = body["version"]
        require(version not in versions, "view", "Allocate distinct versions to methods and evidence.")
        versions[version] = (key({k: v for k, v in body.items() if k != "state"}), body["state"])
    catalog = sources(spec, reader, sig, history, live, versions)
    groups = obligations(projected, spec["questions"], snap["at"])
    plan = dict(scope=same_meaning(spec), epoch=snap["epoch"], projection=projected,
                questions=spec["questions"], groups=groups, eligible=len(catalog))
    require(len(encode(plan)) <= MAX_INPUT, "plan", "Reduce the method view or split the independent recipients.")
    return plan, versions, partition(spec, groups, catalog)


def advance(old, new):
    require(same_meaning(old) == same_meaning(new), "scope",
            "Keep the same run, recipient, purpose, theory, signature, release and grant scope.")
    for external, note in old["questions"].items():
        for field in ("context", "answer_type", "acceptance"):
            require(new["questions"].get(external, {}).get(field) == note[field], "questions." + field,
                    "Retain the original target. Use a fresh request ID for a new question.")
    replay = dict(new["view"], previous=old["view"]["current"])
    require(len(encode(replay)) < MIB, "view", "Keep the joint native replay view within 1 MiB.")
    _, alerts, _ = method_work.prepare(replay)
    return alerts


def explain(spec, info, target, version):
    """Compare one supplier locally. The witness concerns only the conclusion, never a transported premise."""
    pin(target, "target")
    pin(version, "supplier")
    source = next((s for s in spec["library"] if s["version"] == version), None)
    require(source and target in info["groups"], "pair",
            "Choose one permitted target group and supplier from this exact manifest.")
    group = info["groups"][target]
    response = dict(target=target, version=version, uses=group["uses"], authority="none",
                    premises=source["premises"], state="unresolved")
    if not any(use["schedulable"] for use in group["uses"]):
        return dict(response, conflict="budget-or-deadline")
    if source["state"] != "usable":
        return dict(response, conflict="source-" + source["state"])
    view = spec["view"]
    reader = key([view[n] for n in ("run", "consumer", "purpose", "theory")])
    _, live = method_work.current_rows(view["current"], reader, view["signature"])
    for v in source["requires"]:
        if v not in live:
            return dict(response, conflict="unavailable-dependency", version_required=v)
    for field in method_work.PROFILE.split():
        if source["profile"][field] != group["profile"][field]:
            return dict(response, conflict="profile", field=field)
    hit, refusal = compare(view["signature"], source["pattern"], group["goal"], spec["fixed"])
    if refusal:
        return dict(response, **refusal)
    return dict(response, state="candidate", **hit,
                next_check="Interpret every premise, prove preservation and check the exact receiving use.")
