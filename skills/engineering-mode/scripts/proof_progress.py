"""Reconstruct an owner's private cross-references from the existing frontier and project ledgers."""

from collections import Counter, defaultdict
import sqlite3
import time

from engine_io import exact, key, pin, require
from proof_explore import validate

SCHEMA = "nyestack.proof-progress/1"
SCOPE = ("Private navigation only. Owner-supplied links, budgets and target kinds require review. "
         "History cannot authorize use. Revalidate with adopt.py project read and recheck the "
         "correspondence, side conditions and requested artifact.")


def number(n, where):
    require(type(n) is int and 0 <= n < 2**63, where, "Supply a nonnegative count below 2^63.")


def targets(lib, subjects):
    data = lib.table("research-questions.json")
    anchors = validate(lib, data)
    questions = data["questions"]
    require(type(subjects) is dict and 1 <= len(subjects) <= 128, "targets",
            "Identify each external target once, in batches of up to 128.")
    rows, reverse = {}, defaultdict(list)
    for external, ref in subjects.items():
        pin(external, "target")
        exact(ref, "questions investigation goal kind request search", external)
        for label in ("investigation", "goal", "request"):
            pin(ref[label], f"{external}.{label}")
        require(ref["kind"] in ("theorem", "conditional", "construction", "bounded", "refutation",
                                "definition", "correspondence"), external, "Specify the exact requested answer kind.")
        ids = ref["questions"]
        require(type(ids) is list and len(set(ids)) == len(ids) <= 32 and set(ids) <= questions.keys(),
                external, "Use distinct domain IDs, or an empty list for a new question.")
        tags = sorted({tag for i in ids for tag in questions[i]["structures"]})
        links = {i: dict(reference=key([data["source"], i, questions[i]]), anchor=i in anchors,
                         guide=questions[i]["guide"], limits=questions[i]["links"]) for i in ids}
        for tag in tags:
            reverse[tag].append(external)
        rows[external] = dict(ref, questions=links, structures=tags, history=[], proposals=None)
    return rows, {tag: dict(data["structures"][tag], targets=sorted(ids)) for tag, ids in reverse.items()}


def project_tip(store, source):
    import destination
    log = destination.K["Ledger"](store)
    require(log.policy_id == source["policy"] and log.token == source["token"], "project",
            "Rebuild the view from the current, independently supplied project policy and tip.")
    return log


def applications(store, source, rows, provider, view):
    """Expose only the specifically pinned operations and paths. Always preserve polarity."""
    import destination
    exact(source, "token policy links", "project")
    for name in ("token", "policy"):
        pin(source[name], name)
    links = source["links"]
    require(type(links) is list and 1 <= len(links) <= 512, "project.links",
            "List one to 512 permitted receiving applications.")
    report = destination.report(project_tip(store, source))["applications"]
    seen = set()
    for i, link in enumerate(links):
        where = f"project.links[{i}]"
        exact(link, "operation path entry request", where)
        pin(link["request"], where + ".request")
        op, path = link["operation"], link["path"]
        pin(link["entry"], where)
        status = report.get(op, {})
        app = status.get("applications", {}).get(path)
        require(app is not None and (op, path) not in seen and key(app) == link["entry"], where,
                "Select the exact publication, output path and pinned application from owner status once.")
        seen.add((op, path))
        external = app["external"]
        require(external in rows and app["provider"] == provider and
                rows[external]["goal"] == app["goal"] and link["request"] == app["request"], where,
                "Separate other releases, targets and receiving requests.")
        current = app["request"] == rows[external]["request"]
        same = None
        if view is not None:
            same = (current and all(app[k] == view[k] for k in ("run", "consumer", "purpose"))
                    and app["engine"] == view["theory"] and
                    all(app[k] == view["current"][k] for k in ("head", "epoch", "acquisition")))
        record = {k: app[k] for k in ("origin", "version", "needs", "affirmative", "goal", "head", "request",
                                       "evidence", "artifact", "application", "derivation")}
        reopen = not current or same is False or status["retired"] or status["open_support"]
        rows[external]["history"].append(dict(record, entry=link["entry"], same_snapshot=same, same_request=current,
            retired=status["retired"], support_open=bool(status["open_support"]), historical_only=True,
            action="reopen" if reopen else "fresh-read-required"))


def assignable(conn, policy, summary):
    """Mirror pull without expiring or spending anything. All cuts share the physical slots."""
    import frontier_store
    now = int(time.time())
    require(now >= frontier_store.current(conn)["clock"], "clock",
            "Reconcile the controller clock before recommending more work.")
    jobs = conn.execute("""SELECT count(*) FROM jobs WHERE cut=? AND
        (state='waiting' OR (state='leased' AND expires<=? AND tries<?))""",
        (summary["cut"], now, policy["max_attempts"])).fetchone()[0]
    workers, hosts = Counter(), Counter()
    for worker, host in conn.execute("SELECT worker,host FROM reservations WHERE expires>?", (now,)):
        workers[worker] += 1
        hosts[host] += 1
    free = Counter()
    for worker, grant in policy["workers"].items():
        free[grant["host"]] += max(0, grant["slots"] - workers[worker])
    room = sum(min(n, max(0, policy["per_host"] - hosts[h])) for h, n in free.items())
    # Recount at the same time as the retryable jobs, even across an expiry boundary.
    summary["reserved"] = hosts.total()
    return max(0, min(jobs, room, summary["remaining"], summary["capacity"] - summary["reserved"]))


def frontier(db, source, rows, provider):
    import frontier_audit
    import frontier_plan
    import frontier_store
    exact(source, "cut revision", "frontier")
    cut, revision = source["cut"], source["revision"]
    pin(cut, "cut")
    number(revision, "revision")
    with frontier_store.transaction(db) as conn:
        frontier_audit.stable(conn, cut, revision)
        spec = frontier_store.original(conn, cut)
        summary = frontier_store.summary(conn)
        room = assignable(conn, spec["dispatch"], summary)
    info, _, _ = frontier_plan.prepare(spec, provider)
    verify = frontier_audit.reconcile(db, cut, provider)
    require(verify["revision"] == revision and info["questions"].keys() == rows.keys(), "frontier",
            "Match every client and the current search revision. Recheck after any new worker result.")
    for external, client in info["projection"]["clients"].items():
        require(rows[external]["search"] == key([client["goal"], info["questions"][external]]), external,
                "Bind the exact projected goal, context, answer kind and acceptance conditions.")
        rows[external]["proposals"] = dict(client, **info["questions"][external])
    waiting = {}
    for group, work in info["groups"].items():
        uses = work["uses"]
        clients = {use["external"] for use in uses if use["schedulable"]}
        owners = {rows[n]["investigation"] for n in clients}
        waiting[group] = dict(work, eligible_clients=len(clients), reported_investigations=len(owners))
    order = sorted(waiting, key=lambda k: (-waiting[k]["reported_investigations"], k))
    # Cross-context hits can motivate a generalization. Keep obligations in
    # separate groups even when the printed proof goal and profile agree.
    shared = defaultdict(list)
    for group, work in waiting.items():
        if work["eligible_clients"]:
            shared[key([work["goal"], work["profile"]])].append(group)
    opportunities = []
    for pattern, groups in shared.items():
        ready = {u["external"] for g in groups for u in waiting[g]["uses"] if u["schedulable"]}
        investigations = {rows[n]["investigation"] for n in ready}
        if len(groups) > 1 and len(investigations) > 1:
            opportunities.append(dict(pattern=pattern, distinct_groups=sorted(groups),
                                      reported_investigations=len(investigations), requires_translation=True))
    opportunities.sort(key=lambda row: (-row["reported_investigations"], row["pattern"]))
    result = dict(verification=verify, resources=summary, waiting=waiting, order=order, opportunities=opportunities)
    return spec["view"], result, room


def pressure(room, rows, queue):
    """Avoid proposing more pages when independent replay already has a full queue."""
    exact(queue, "slots pending", "replay")
    for label, n in queue.items():
        number(n, "replay." + label)
    ready = sum(offer.get("ready") is True for row in rows.values()
                for offer in (row["proposals"] or {}).get("offers", []))
    free = max(0, queue["slots"] - queue["pending"])
    return dict(queue, ready_offers=ready, suggested_additional_leases=min(free, room), authority="none")


def progress(lib, document, db, store):
    exact(document, "schema provider targets frontier project replay", "progress")
    require(document["schema"] == SCHEMA and document["provider"] == lib.release, "progress",
            "Use the current pinned release and supported progress view.")
    source, project = document["frontier"], document["project"]
    require((db is None) == (source is None) and (store is None) == (project is None), "progress",
            "Supply explicit local paths for exactly the pinned ledgers. Mark missing sources null.")
    rows, index = targets(lib, document["targets"])
    view = report = None
    room = 0
    if db is None:
        require(all(row["search"] is None for row in rows.values()), "search",
                "Supply the pinned frontier or explicitly mark search unavailable.")
    try:
        if db is not None:
            view, report, room = frontier(db, source, rows, lib.release)
        if store is not None:
            applications(store, project, rows, lib.release, view)
        if db is not None:
            import frontier_audit
            import frontier_store
            with frontier_store.transaction(db) as conn:
                frontier_audit.stable(conn, source["cut"], source["revision"])
        if store is not None:
            project_tip(store, project)
    except sqlite3.Error as exc:
        raise ValueError("ledger: NYE-MAP-03 read failed. Check owner history and rerun progress.") from exc
    result = dict(schema=SCHEMA, authority="none", scope=SCOPE, source=key(document), provider=lib.release,
                  targets=rows, structures=index, frontier=report, project_tip=project["token"] if project else None,
                  replay=pressure(room, rows, document["replay"]))
    return dict(result, digest=key(result))
