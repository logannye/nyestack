"""Reconstruct the expected frontier from the owner's pinned bytes, independent of the live job inventory."""

from collections import Counter

from engine_io import decode, encode, key, require
import frontier_plan as plan
import frontier_store as store
from frontier_work import WIRE, check_hits, search


def confirm(condition, field):
    require(condition, field, "Preserve the log and reconcile the discrepancy with the pinned manifest.")


def stable(db, cut, revision):
    head = store.current(db)
    require(head["cut"] == cut and head["changed"] == revision, "revision",
            "Retry reconciliation after the current assignments settle. Use a single stable cut.")


def accounting(db, settings, head):
    """Include pre-advance costs and any reservations still held in an earlier cut."""
    fields = (("credits", "credits"), ("capacity", "capacity"), ("per_host", "per_host"),
              ("lease_seconds", "seconds"), ("max_attempts", "retries"))
    confirm(all(settings[a] == head[b] for a, b in fields), "dispatch")
    confirm(head["spent"] == store.one(db, "SELECT count(*) FROM attempts")[0] <= head["credits"], "charges")
    actual = {r["worker"]: dict(host=r["host"], slots=r["slots"])
              for r in db.execute("SELECT * FROM grants WHERE cut=?", (head["cut"],))}
    confirm(actual == settings["workers"], "roster")
    used = Counter()
    for r in db.execute("""SELECT r.*, a.host AS assigned, a.worker AS principal, a.result, a.expires AS due
                         FROM reservations r LEFT JOIN attempts a ON r.ticket=a.ticket"""):
        confirm(r["assigned"] == r["host"] and r["principal"] == r["worker"]
                and r["due"] == r["expires"] and r["result"] is None, "reservation")
        used.update([("worker", r["worker"]), ("host", r["host"]), ("scope", "")])
    counts = {(r["level"], r["name"]): r["n"] for r in db.execute("SELECT * FROM usage WHERE n<>0")}
    confirm(dict(used) == counts, "usage")
    missing = store.one(db, """SELECT 1 FROM attempts a LEFT JOIN reservations r ON a.ticket=r.ticket
                        WHERE a.result IS NULL AND a.expires>? AND r.ticket IS NULL LIMIT 1""", head["clock"])
    confirm(not missing, "reservation")


def batch(path, cut, revision, start):
    """Copy one bounded page under a read lock. Run all structural comparisons after releasing it."""
    with store.transaction(path) as db:
        stable(db, cut, revision)
        query = """SELECT j.*, t.body AS target_body, p.body AS page_body FROM jobs j
                   LEFT JOIN targets t ON t.cut=j.cut AND t.gid=j.gid
                   LEFT JOIN pages p ON p.cut=j.cut AND p.page=j.page
                   WHERE j.cut=? AND j.number>=? AND j.number<? ORDER BY j.number"""
        rows = []
        for job in db.execute(query, (cut, start, start + 32)):
            events = db.execute("SELECT * FROM attempts WHERE cut=? AND number=? ORDER BY generation LIMIT 65",
                                (cut, job["number"])).fetchall()
            rows.append((job, events))
        return rows


def attempts(policy, job, events):
    field = "jobs[" + str(job["number"]) + "].attempts"
    confirm(len(events) == job["tries"] <= policy["max_attempts"], field)
    prior = 0
    for n, event in enumerate(events, 1):
        grant = policy["workers"].get(event["worker"])
        confirm(grant and event["host"] == grant["host"] and event["generation"] == n
                and event["issued"] >= prior and event["expires"] == event["issued"] + policy["lease_seconds"],
                field)
        prior = event["expires"]
        if n < len(events) or job["state"] != "returned":
            confirm(all(event[k] is None for k in ("result", "receipt", "recorded")), field)
    if not events:
        confirm(job["state"] == "waiting" and job["ticket"] is None, field)
        return None
    last = events[-1]
    confirm(job["state"] in ("leased", "returned") and
            all(job[k] == last[k] for k in ("worker", "ticket", "host", "expires")), field)
    if job["state"] == "leased":
        return None
    confirm(last["recorded"] is not None and last["issued"] <= last["recorded"] < last["expires"]
            and last["result"] is not None, field)
    return last


def reconcile(path, cut, provider):
    with store.transaction(path) as db:
        head = store.current(db)
        require(head["cut"] == cut and head["provider"] == provider, "cut",
                "Reconcile only the current owner view under its pinned provider.")
        revision = head["changed"]
        spec = store.original(db, cut)
        saved = store.one(db, "SELECT * FROM cuts WHERE cut=?", cut)
        parent = store.original(db, saved["parent"]) if saved["parent"] else None
        policy = spec["dispatch"]
        accounting(db, policy, head)
        jobs = store.one(db, "SELECT count(*) FROM jobs WHERE cut=?", cut)[0]
        charged = store.one(db, "SELECT count(*) FROM attempts WHERE cut=?", cut)[0]
        reverse = dict(db.execute("SELECT version,page FROM suppliers WHERE cut=?", (cut,)))
    info, _, (targets, pages, expected) = plan.prepare(spec, provider)
    alerts = plan.advance(parent, spec) if parent else []
    confirm(saved["epoch"] == info["epoch"] and saved["projection"] == encode(info)
            and saved["wake"] == encode(alerts), "plan")
    confirm(jobs == len(expected), "jobs.count")
    confirm(reverse == {v: p for p, page in pages.items() for v in page["versions"]}, "suppliers")
    total, returned, omitted, hits = 0, 0, 0, 0
    first_gap = None
    for start in range(0, jobs, 32):
        rows = batch(path, cut, revision, start)
        confirm(len(rows) == min(32, jobs - start), "jobs.page")
        for number, (job, events) in enumerate(rows, start):
            group, page = expected[number]
            target = targets[group]
            payload = pages[page]
            confirm(job["number"] == number and (job["gid"], job["page"]) == (group, page)
                    and job["target_body"] == encode(target) and job["page_body"] == encode(payload),
                    "jobs[" + str(number) + "]")
            last = attempts(policy, job, events)
            total += len(events)
            if last is None:
                first_gap = first_gap or dict(number=number, cause="unreturned")
                continue
            returned += 1
            fragment = dict(target, patterns=payload["patterns"])
            result = decode(last["result"], "return")
            digest = check_hits(fragment, result)
            confirm(last["receipt"] == key([WIRE, last["worker"], cut, last["intent"], last["ticket"], digest]),
                    "receipt")
            hits += len(result)
            if search(fragment) != result:
                omitted += 1
                first_gap = first_gap or dict(number=number, cause="missing-hits")
    confirm(total == charged, "attempts")
    with store.transaction(path) as db:
        stable(db, cut, revision)
    state = "no-jobs" if not jobs else "incomplete" if first_gap else "reproduced"
    return dict(schema=plan.SCHEMA, cut=cut, revision=revision, state=state, jobs=jobs, returned=returned,
                pages_with_omissions=omitted, hits=hits, first_gap=first_gap, attempts=total,
                cumulative_charges=head["spent"], authority="none")
