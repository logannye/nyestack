"""Check visible versioned rows against fresh reconstruction at each promised prefix."""


def _text(value, where):
    if type(value) is not str or not 1 <= len(value) <= 128 or not value.isprintable() or value != value.strip():
        raise ValueError(f"{where}: use 1 to 128 printable characters without outer whitespace")


def _rows(rows, where, *, visible=False):
    if type(rows) is not list or len(rows) > 4096:
        raise ValueError(f"{where}: give a list of at most 4096 rows for this bounded replay")
    seen = {}
    for i, row in enumerate(rows):
        path = f"{where}[{i}]"
        if type(row) is not list or len(row) != 3:
            raise ValueError(f"{path}: supply [key, revision, value] including explicit null for a delete")
        key, revision, value = row
        _text(key, path + "[0]")
        if type(revision) is not int or not 1 <= revision < 2**63:
            raise ValueError(f"{path}[1]: use a positive signed 64-bit revision")
        if type(value) is str:
            _text(value, path + "[2]")
        elif value is None:
            if visible:
                raise ValueError(f"{path}[2]: keep deletion history out of the visible rows")
        elif type(value) is not int or not -(2**63) <= value < 2**63:
            raise ValueError(f"{path}[2]: supply a signed 64-bit integer, text or null")
        if visible and key in seen:
            raise ValueError(f"{path}: return one current row per visible key")
        identity = key if visible else (key, revision)
        if identity in seen and seen[identity] != value:
            raise ValueError(f"{path}: resolve conflicting payloads before reusing a revision")
        seen[identity] = value


def validate(policy):
    if type(policy) is not dict or policy.keys() != {"snapshot", "cuts"}:
        raise ValueError("policy: pin snapshot and cuts before observing publications")
    _text(policy["snapshot"], "policy.snapshot")
    cuts = policy["cuts"]
    if type(cuts) is not list or not 1 <= len(cuts) <= 64:
        raise ValueError("policy.cuts: pin 1 to 64 published event counts, including the final one")
    previous = -1
    for i, cut in enumerate(cuts):
        if type(cut) is not int or not previous < cut <= 4096:
            raise ValueError(f"policy.cuts[{i}]: use increasing prefix lengths from 0 through 4096")
        previous = cut


def _compare(events, rows, site):
    # Rebuild from the prefix alone. Resolve the winner before interpreting a deletion.
    latest = {}
    for key, revision, value in sorted(events, key=lambda e: e[1], reverse=True):
        latest.setdefault(key, (revision, value))
    for i, (key, revision, value) in enumerate(rows):
        if latest.pop(key, None) != (revision, value):
            raise ValueError(f"{site}.rows[{i}]: row differs from the required prefix. Check the cutoff. "
                             "Invalidate affected keys and retain the newest revision even after deletion")
    if any(value is not None for _, value in latest.values()):
        raise ValueError(f"{site}.rows: missing live key. Include newly eligible rows when refreshing the view")


def check(policy, facts):
    validate(policy)
    if type(facts) is not dict or facts.keys() != {"snapshot", "events", "views"}:
        raise ValueError("facts: supply snapshot, ordered events and independent readbacks in views")
    if facts["snapshot"] != policy["snapshot"]:
        raise ValueError("facts.snapshot: read the view and input history from the pinned snapshot")
    cuts = policy["cuts"]
    events, views = facts["events"], facts["views"]
    _rows(events, "facts.events")
    if len(events) != cuts[-1]:
        raise ValueError("facts.events: provide the entire history ending at the final pinned cut")
    if type(views) is not list or len(views) != len(cuts):
        raise ValueError("facts.views: supply one readback for every promised cut")
    for i, (cut, view) in enumerate(zip(cuts, views)):
        site = f"facts.views[{i}]"
        if (type(view) is not dict or view.keys() != {"after", "rows"} or
                type(view["after"]) is not int or view["after"] != cut):
            raise ValueError(f"{site}: supply rows observed after exactly {cut} deliveries")
        _rows(view["rows"], site + ".rows", visible=True)
        _compare(events[:cut], view["rows"], site)
    return {"deliveries": len(events), "cuts": len(views), "final_rows": len(views[-1]["rows"])}


def example():
    policy = {"snapshot": "catalog-7", "cuts": [1, 3, 4]}
    events = [["a", 1, 5], ["a", 3, None], ["a", 2, 4], ["a", 4, 0]]
    views = [{"after": 1, "rows": [["a", 1, 5]]}, {"after": 3, "rows": []},
             {"after": 4, "rows": [["a", 4, 0]]}]
    stale = {"after": 3, "rows": [["a", 2, 4]]}
    good = {"snapshot": "catalog-7", "events": events, "views": views}
    return policy, good, {**good, "views": [views[0], stale, views[2]]}
